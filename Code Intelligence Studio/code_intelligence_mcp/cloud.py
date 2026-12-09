"""Authenticated cloud API and PWA backend for Code Intelligence Studio.

All registered engineering tools and specialist skills are exposed to the authenticated
owner. Imported repositories are treated as untrusted data; execute project code only
when explicitly requested by the owner and understand it runs with the service user's
permissions unless a separately configured sandbox is used.
"""
from __future__ import annotations

import base64
import copy
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import shutil
import stat
import tempfile
import time
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from tempfile import SpooledTemporaryFile
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler

from fastapi import FastAPI, HTTPException, Request as FastAPIRequest
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from . import __version__
from . import server as local_server
from . import skills as skill_registry
from . import oauth as oauth_server
from . import onedrive as onedrive_store
from . import memory as memory_store

APP_NAME = "Code Intelligence Studio"
SESSION_COOKIE = "cis_session"
SESSION_TTL_SECONDS = 12 * 60 * 60
MAX_REQUEST_BYTES = 1_200_000
MAX_ARCHIVE_BYTES = 50 * 1024 * 1024
MAX_EXTRACTED_BYTES = 100 * 1024 * 1024
MAX_FILES = 5_000
MAX_FILE_BYTES = 1_000_000
MAX_LOGIN_ATTEMPTS = 6
LOGIN_WINDOW_SECONDS = 10 * 60
LOGIN_ATTEMPTS: dict[str, list[float]] = {}

# The authenticated owner receives the complete tool registry. Operations that
# execute code or mutate files are described in their tool schemas.
DISABLED_REMOTE_TOOLS: frozenset[str] = frozenset()
WEB_DIR = Path(__file__).resolve().parent / "web"


def _env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _data_dir() -> Path:
    return Path(os.environ.get("CODE_INTELLIGENCE_DATA_DIR", "/data")).expanduser().resolve()


def _workspace_dir() -> Path:
    path = _data_dir() / "workspaces"
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        path.chmod(0o700)
    except OSError:
        pass
    return path


def _config() -> tuple[str, str]:
    return os.environ.get("APP_PASSWORD", ""), os.environ.get("APP_SECRET", "")


def _require_ui_config() -> tuple[str, str]:
    password, secret = _config()
    if len(password) < 14 or len(secret) < 32:
        raise HTTPException(
            status_code=503,
            detail="The service owner must configure APP_PASSWORD (14+ characters) and APP_SECRET (32+ characters).",
        )
    return password, secret


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def create_session(secret: str, now: int | None = None) -> str:
    issued = int(time.time() if now is None else now)
    payload = f"{issued}:{secrets.token_urlsafe(18)}".encode("utf-8")
    signature = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).digest()
    return f"{_b64(payload)}.{_b64(signature)}"


def verify_session(token: str | None, secret: str, now: int | None = None) -> bool:
    if not token or "." not in token:
        return False
    try:
        payload_part, signature_part = token.split(".", 1)
        payload = _unb64(payload_part)
        supplied = _unb64(signature_part)
        expected = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).digest()
        if not hmac.compare_digest(supplied, expected):
            return False
        issued_text, nonce = payload.decode("utf-8").split(":", 1)
        issued = int(issued_text)
        current = int(time.time() if now is None else now)
        return bool(nonce) and 0 <= current - issued <= SESSION_TTL_SECONDS
    except (ValueError, UnicodeDecodeError, TypeError):
        return False


def _check_login_rate(client_key: str) -> None:
    now = time.monotonic()
    recent = [stamp for stamp in LOGIN_ATTEMPTS.get(client_key, []) if now - stamp < LOGIN_WINDOW_SECONDS]
    if len(recent) >= MAX_LOGIN_ATTEMPTS:
        raise HTTPException(status_code=429, detail="Too many login attempts. Try again later.")
    recent.append(now)
    LOGIN_ATTEMPTS[client_key] = recent
    if len(LOGIN_ATTEMPTS) > 10_000:
        for key, stamps in list(LOGIN_ATTEMPTS.items()):
            kept = [stamp for stamp in stamps if now - stamp < LOGIN_WINDOW_SECONDS]
            if kept:
                LOGIN_ATTEMPTS[key] = kept
            else:
                LOGIN_ATTEMPTS.pop(key, None)
            if len(LOGIN_ATTEMPTS) <= 8_000:
                break


def _require_ui_session(request: FastAPIRequest) -> None:
    _, secret = _require_ui_config()
    if not verify_session(request.cookies.get(SESSION_COOKIE), secret):
        raise HTTPException(status_code=401, detail="Sign-in required.")


def _require_mcp_oauth(request: FastAPIRequest) -> None:
    if not oauth_server.is_ready():
        raise HTTPException(status_code=503, detail="OAuth is not enabled: durable OAuth state storage has not been verified.")
    supplied = request.headers.get("authorization", "")
    scheme, _, token = supplied.partition(" ")
    metadata = os.environ.get("PUBLIC_ORIGIN", "").rstrip("/") + "/.well-known/oauth-protected-resource"
    challenge = f'Bearer resource_metadata="{metadata}", scope="cis:tools"'
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="OAuth access token is required.", headers={"WWW-Authenticate": challenge})
    try:
        oauth_server.verify_access_token(token)
    except HTTPException:
        raise HTTPException(status_code=401, detail="OAuth access token is invalid or expired.", headers={"WWW-Authenticate": challenge})


def _check_same_origin(request: FastAPIRequest) -> None:
    origin = request.headers.get("origin")
    if not origin:
        return
    parsed = urlsplit(origin)
    expected_origin = os.environ.get("PUBLIC_ORIGIN", "").strip()
    if expected_origin:
        allowed = origin.rstrip("/") == expected_origin.rstrip("/")
    else:
        allowed = bool(parsed.netloc) and parsed.netloc.lower() == request.headers.get("host", "").lower()
    if not allowed:
        raise HTTPException(status_code=403, detail="Cross-origin request rejected.")


def _onedrive_configured() -> bool:
    return bool(os.environ.get("ONEDRIVE_CLIENT_ID") and os.environ.get("ONEDRIVE_BOOTSTRAP_REFRESH_TOKEN"))


def _persist_workspace(workspace_id: str, folder: Path, metadata: dict[str, Any]) -> None:
    if not _onedrive_configured():
        return
    store = onedrive_store._client()
    store.ensure_folder(f"projects/{workspace_id}")
    archive_buffer = io.BytesIO()
    with zipfile.ZipFile(archive_buffer, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for item in sorted(folder.rglob("*")):
            if item.is_symlink():
                raise HTTPException(status_code=400, detail="Workspace contains a symlink and cannot be persisted.")
            if not item.is_file():
                continue
            relative = item.relative_to(folder).as_posix()
            archive.write(item, "workspace/" + relative)
            if archive_buffer.tell() > MAX_ARCHIVE_BYTES:
                raise HTTPException(status_code=413, detail="Compressed workspace exceeds the 50 MB OneDrive import limit.")
    archive_bytes = archive_buffer.getvalue()
    if len(archive_bytes) > MAX_ARCHIVE_BYTES:
        raise HTTPException(status_code=413, detail="Compressed workspace exceeds the 50 MB OneDrive import limit.")
    encrypted_archive = store.encrypt_blob(archive_bytes, "workspace-snapshot-v1")
    if len(encrypted_archive) > MAX_ARCHIVE_BYTES:
        raise HTTPException(status_code=413, detail="Encrypted workspace snapshot exceeds the 50 MB OneDrive limit.")
    store.write_file(f"projects/{workspace_id}/workspace.zip.enc", encrypted_archive)
    metadata_bytes = json.dumps(metadata, separators=(",", ":")).encode("utf-8")
    store.write_file(f"projects/{workspace_id}/metadata.json.enc",
                     store.encrypt_blob(metadata_bytes, "workspace-metadata-v1"))


def _restore_workspace(workspace_id: str, base: Path) -> Path:
    if not _onedrive_configured():
        raise HTTPException(status_code=404, detail="Workspace not found.")
    store = onedrive_store._client()
    try:
        metadata_encrypted = store.read_file(f"projects/{workspace_id}/metadata.json.enc")
        archive_encrypted = store.read_file(f"projects/{workspace_id}/workspace.zip.enc")
        metadata = json.loads(store.decrypt_blob(metadata_encrypted, "workspace-metadata-v1").decode("utf-8"))
        archive = store.decrypt_blob(archive_encrypted, "workspace-snapshot-v1")
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=404, detail="Workspace snapshot is unavailable or invalid.") from exc
    if not isinstance(metadata, dict) or metadata.get("workspace_id") != workspace_id:
        raise HTTPException(status_code=404, detail="Workspace metadata does not match its identifier.")
    stage = base / (workspace_id + ".restore")
    final = base / workspace_id
    if stage.is_symlink() or final.is_symlink():
        raise HTTPException(status_code=404, detail="Workspace path is not valid.")
    shutil.rmtree(stage, ignore_errors=True)
    try:
        safe_extract_zip(io.BytesIO(archive), stage)
        repo = stage / "repo"
        if not repo.is_dir() or not (stage / "metadata.json").is_file():
            raise HTTPException(status_code=400, detail="OneDrive workspace archive is incomplete.")
        (stage / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        (stage / "metadata.json").chmod(0o600)
        stage.rename(final)
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    return final / "repo"


def _workspace_path(workspace_id: str) -> Path:
    if not isinstance(workspace_id, str) or not re.fullmatch(r"[0-9a-f]{32}", workspace_id):
        raise HTTPException(status_code=404, detail="Workspace not found.")
    base = _workspace_dir().resolve()
    candidate = base / workspace_id
    if candidate.is_symlink():
        raise HTTPException(status_code=404, detail="Workspace not found.")
    if not candidate.is_dir():
        return _restore_workspace(workspace_id, base)
    folder = candidate.resolve()
    if not folder.is_relative_to(base):
        raise HTTPException(status_code=404, detail="Workspace not found.")
    metadata_path = folder / "metadata.json"
    repo_path = folder / "repo"
    if not metadata_path.is_file() or not repo_path.is_dir() or repo_path.is_symlink():
        raise HTTPException(status_code=404, detail="Workspace not found.")
    return repo_path


def _workspace_metadata(workspace_id: str) -> dict[str, Any]:
    _workspace_path(workspace_id)
    folder = _workspace_dir() / workspace_id
    try:
        data = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Workspace not found.")
    return data


def list_workspaces() -> list[dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    for folder in sorted(_workspace_dir().iterdir()):
        if not folder.is_dir() or folder.is_symlink() or not re.fullmatch(r"[0-9a-f]{32}", folder.name):
            continue
        try:
            item = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
            if (folder / "repo").is_dir() and item.get("workspace_id") == folder.name:
                by_id[folder.name] = item
        except (OSError, ValueError, TypeError):
            continue
    if _onedrive_configured():
        remote = onedrive_store._client().list_folder("projects")
        for entry in remote["items"]:
            workspace_id = entry.get("name", "")
            if not entry.get("is_folder") or not re.fullmatch(r"[0-9a-f]{32}", workspace_id) or workspace_id in by_id:
                continue
            try:
                encrypted = onedrive_store._client().read_file(f"projects/{workspace_id}/metadata.json.enc")
                item = json.loads(onedrive_store._client().decrypt_blob(encrypted, "workspace-metadata-v1").decode("utf-8"))
                if isinstance(item, dict) and item.get("workspace_id") == workspace_id:
                    by_id[workspace_id] = item
            except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
                continue
    return sorted(by_id.values(), key=lambda row: row.get("created_at", ""), reverse=True)


class _GitHubRedirectHandler(HTTPRedirectHandler):
    """Forward credentials only to GitHub's API or archive host over HTTPS."""

    def __init__(self, token: str | None):
        super().__init__()
        self.token = token

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urlsplit(newurl)
        if parsed.scheme != "https" or parsed.hostname not in {"api.github.com", "codeload.github.com"}:
            raise HTTPError(newurl, code, "Unexpected GitHub redirect target", headers, fp)
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None and self.token and parsed.hostname == "codeload.github.com":
            redirected.add_unredirected_header("Authorization", "Bearer " + self.token)
        return redirected


def _github_request(url: str, token: str | None = None, *, binary: bool = False) -> Any:
    headers = {
        "Accept": "application/vnd.github+json" if not binary else "application/vnd.github+json",
        "User-Agent": "Code-Intelligence-Studio/0.8",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token is not None:
        if not isinstance(token, str) or not 20 <= len(token) <= 1000 or "\n" in token:
            raise HTTPException(status_code=400, detail="The GitHub token format is invalid.")
        headers["Authorization"] = f"Bearer {token}"
    request = Request(url, headers=headers)
    opener = build_opener(_GitHubRedirectHandler(token))
    try:
        with opener.open(request, timeout=35) as response:
            if binary:
                final_host = urlsplit(response.geturl()).hostname or ""
                if final_host not in {"api.github.com", "codeload.github.com", "github.com"}:
                    raise HTTPException(status_code=502, detail="GitHub returned an unexpected archive host.")
                spool = SpooledTemporaryFile(max_size=5 * 1024 * 1024, mode="w+b")
                total = 0
                while True:
                    chunk = response.read(64 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_ARCHIVE_BYTES:
                        spool.close()
                        raise HTTPException(status_code=413, detail="Repository archive exceeds the 50 MB import limit.")
                    spool.write(chunk)
                spool.seek(0)
                return spool
            raw = response.read(5 * 1024 * 1024 + 1)
            if len(raw) > 5 * 1024 * 1024:
                raise HTTPException(status_code=413, detail="GitHub response is too large.")
            return json.loads(raw.decode("utf-8"))
    except HTTPException:
        raise
    except HTTPError as exc:
        if exc.code == 401:
            raise HTTPException(status_code=401, detail="GitHub rejected the supplied token.")
        if exc.code == 403:
            raise HTTPException(status_code=403, detail="GitHub denied access or its API rate limit was reached.")
        if exc.code == 404:
            raise HTTPException(status_code=404, detail="Repository or reference not found, or token lacks access.")
        raise HTTPException(status_code=502, detail=f"GitHub request failed with HTTP {exc.code}.")
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=f"GitHub request failed: {type(exc).__name__}.")


def list_github_repositories(token: str) -> list[dict[str, Any]]:
    if not token:
        raise HTTPException(status_code=400, detail="Enter a GitHub token to list private and accessible repositories.")
    payload = _github_request("https://api.github.com/user/repos?per_page=100&sort=updated&affiliation=owner,collaborator,organization_member", token)
    if not isinstance(payload, list):
        raise HTTPException(status_code=502, detail="GitHub returned an unexpected repository response.")
    return [
        {
            "full_name": row.get("full_name"),
            "default_branch": row.get("default_branch"),
            "private": bool(row.get("private")),
            "html_url": row.get("html_url"),
            "updated_at": row.get("updated_at"),
        }
        for row in payload
        if isinstance(row, dict) and isinstance(row.get("full_name"), str)
    ]


def safe_extract_zip(archive_file: Any, destination: Path) -> dict[str, int]:
    destination.mkdir(parents=True, exist_ok=False)
    file_count = 0
    skipped_large = 0
    total_bytes = 0
    archive_root: str | None = None
    seen: set[str] = set()
    with zipfile.ZipFile(archive_file) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_FILES * 2:
            raise HTTPException(status_code=413, detail="Repository archive contains too many entries.")
        for info in infos:
            raw_name = info.filename
            if not raw_name or "\\" in raw_name:
                raise HTTPException(status_code=400, detail="Repository archive contains an unsafe path.")
            member = PurePosixPath(raw_name)
            if member.is_absolute() or any(part in {"", ".", ".."} for part in member.parts):
                raise HTTPException(status_code=400, detail="Repository archive contains an unsafe path.")
            if ":" in member.parts[0]:
                raise HTTPException(status_code=400, detail="Repository archive has an unexpected layout.")
            if archive_root is None:
                archive_root = member.parts[0]
            if member.parts[0] != archive_root:
                raise HTTPException(status_code=400, detail="Repository archive contains multiple root folders.")
            if len(member.parts) == 1:
                if info.is_dir():
                    continue
                raise HTTPException(status_code=400, detail="Repository archive has an unexpected layout.")
            relative_parts = member.parts[1:]
            if not relative_parts:
                continue
            if any(part.casefold() in {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"} for part in relative_parts[:-1]):
                continue
            filename = relative_parts[-1].casefold()
            if (
                (filename.startswith(".env.") and filename not in {".env.example", ".env.sample", ".env.template"})
                or filename in {".env", ".npmrc", ".pypirc", ".dockerconfigjson", ".git-credentials", ".netrc", "id_rsa", "id_ed25519"}
                or filename.endswith((".pem", ".key", ".p12", ".pfx"))
            ):
                continue
            mode = info.external_attr >> 16
            kind = stat.S_IFMT(mode)
            if kind not in {0, stat.S_IFREG, stat.S_IFDIR}:
                raise HTTPException(status_code=400, detail="Repository archive contains a link or special file.")
            if info.is_dir() or kind == stat.S_IFDIR:
                continue
            if len(relative_parts) > 80:
                raise HTTPException(status_code=400, detail="Repository archive path is too deep.")
            if info.file_size < 0 or info.file_size > MAX_FILE_BYTES:
                skipped_large += 1
                continue
            file_count += 1
            if file_count > MAX_FILES:
                raise HTTPException(status_code=413, detail="Repository contains more than 5,000 files.")
            relative = PurePosixPath(*relative_parts)
            rel_key = relative.as_posix().casefold()
            if rel_key in seen:
                raise HTTPException(status_code=400, detail="Repository archive contains duplicate file paths.")
            seen.add(rel_key)
            target = destination.joinpath(*relative.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            resolved_parent = target.parent.resolve()
            if not resolved_parent.is_relative_to(destination.resolve()):
                raise HTTPException(status_code=400, detail="Repository archive path escapes the workspace.")
            try:
                with archive.open(info, "r") as source, target.open("xb") as output:
                    copied = 0
                    while True:
                        chunk = source.read(64 * 1024)
                        if not chunk:
                            break
                        copied += len(chunk)
                        if copied > MAX_FILE_BYTES:
                            raise HTTPException(status_code=413, detail="Repository file exceeds the 1 MB file limit.")
                        total_bytes += len(chunk)
                        if total_bytes > MAX_EXTRACTED_BYTES:
                            raise HTTPException(status_code=413, detail="Repository expands beyond the 100 MB import limit.")
                        output.write(chunk)
                target.chmod(0o600)
            except FileExistsError:
                raise HTTPException(status_code=400, detail="Repository archive contains duplicate file paths.")
    if file_count == 0:
        raise HTTPException(status_code=400, detail="No eligible source files were found in the repository archive.")
    return {"files_imported": file_count, "large_files_skipped": skipped_large, "bytes_imported": total_bytes}


def import_github_repository(owner: str, repo: str, ref: str | None, token: str | None) -> dict[str, Any]:
    if not isinstance(owner, str) or not isinstance(repo, str):
        raise HTTPException(status_code=400, detail="Enter a valid GitHub owner and repository name.")
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", owner) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", repo):
        raise HTTPException(status_code=400, detail="Enter a valid GitHub owner and repository name.")
    repo_url = f"https://api.github.com/repos/{quote(owner, safe='')}/{quote(repo, safe='')}"
    repo_info = _github_request(repo_url, token)
    if not isinstance(repo_info, dict) or not isinstance(repo_info.get("default_branch"), str):
        raise HTTPException(status_code=502, detail="GitHub returned incomplete repository metadata.")
    selected_ref = (ref or repo_info["default_branch"]).strip()
    if not selected_ref or len(selected_ref) > 250 or "\n" in selected_ref:
        raise HTTPException(status_code=400, detail="Enter a valid branch, tag or commit reference.")
    archive_url = repo_url + "/zipball/" + quote(selected_ref, safe="")
    archive = _github_request(archive_url, token, binary=True)

    workspace_id = uuid.uuid4().hex
    base = _workspace_dir()
    stage = base / (workspace_id + ".staging")
    final = base / workspace_id
    try:
        stage.mkdir(mode=0o700)
        repo_path = stage / "repo"
        stats = safe_extract_zip(archive, repo_path)
        metadata = {
            "workspace_id": workspace_id,
            "full_name": repo_info.get("full_name") or f"{owner}/{repo}",
            "default_branch": repo_info["default_branch"],
            "ref": selected_ref,
            "private": bool(repo_info.get("private")),
            "html_url": repo_info.get("html_url"),
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **stats,
        }
        (stage / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        (stage / "metadata.json").chmod(0o600)
        stage.rename(final)
        _persist_workspace(workspace_id, final, metadata)
        return metadata
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        shutil.rmtree(final, ignore_errors=True)
        raise
    finally:
        archive.close()


def _remote_tool_definitions() -> list[dict[str, Any]]:
    results = []
    for original in local_server.list_tools():
        item = copy.deepcopy(original)
        schema = item.get("inputSchema") or {}
        properties = schema.get("properties") or {}
        if "project_root" in properties:
            properties.pop("project_root", None)
            properties["workspace_id"] = {
                "type": "string",
                "description": "Workspace ID returned when importing a GitHub repository.",
            }
            required = [field for field in (schema.get("required") or []) if field != "project_root"]
            if "workspace_id" not in required:
                required.append("workspace_id")
            schema["required"] = required
        item["_meta"] = {"securitySchemes": [{"type": "oauth2", "scopes": ["cis:tools"]}]}
        results.append(item)
    return sorted(results, key=lambda tool: tool.get("name", ""))


REMOTE_TOOLS = {tool["name"]: tool for tool in _remote_tool_definitions()}


def invoke_remote_tool(name: str, arguments: dict[str, Any] | None = None) -> Any:
    if name not in REMOTE_TOOLS:
        raise HTTPException(status_code=404, detail="Tool is not available in the cloud service.")
    args = dict(arguments or {})
    schema = REMOTE_TOOLS[name].get("inputSchema") or {}
    if "workspace_id" in (schema.get("properties") or {}):
        if "project_root" in args:
            raise HTTPException(status_code=400, detail="Absolute project paths are not accepted by the cloud API.")
        workspace_id = args.pop("workspace_id", None)
        args["project_root"] = str(_workspace_path(workspace_id))
    try:
        return local_server.call_tool(name, args)
    except (ValueError, TypeError, OSError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Tool failed: {type(exc).__name__}.")


def _jsonrpc_reply(request_id: Any, result: Any = None, error: dict[str, Any] | None = None) -> dict[str, Any]:
    message: dict[str, Any] = {"jsonrpc": "2.0", "id": request_id}
    message["error" if error else "result"] = error if error else result
    return message


def _mcp_handle(message: dict[str, Any]) -> dict[str, Any] | None:
    method = message.get("method")
    request_id = message.get("id")
    params = message.get("params") or {}
    if method == "initialize":
        offered = params.get("protocolVersion", "2025-11-25")
        supported = {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"}
        version = offered if isinstance(offered, str) and offered in supported else "2025-11-25"
        return _jsonrpc_reply(request_id, {
            "protocolVersion": version,
            "capabilities": {
                "tools": {"listChanged": False},
                "resources": {"subscribe": False, "listChanged": False},
                "prompts": {"listChanged": False},
            },
            "serverInfo": {"name": "code-intelligence-studio-cloud", "version": __version__},
            "instructions": (
                "Code Intelligence Studio exposes the complete registered engineering toolset. "
                "Import a GitHub repository first and pass its workspace_id to project tools. "
                "Use resources/list to discover all specialist skills and resources/read to load "
                "their complete instructions; prompts/list and prompts/get are also supported. "
                + skill_registry.instruction_catalog() + " "
                "Tools include analysis, file mutation and selected test/quality execution. "
                "Execution and writes run with this service user's permissions, not in a sandbox; "
                "inspect commands and targets before invoking them."
            ),
        })
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return _jsonrpc_reply(request_id, {})
    if method == "tools/list":
        return _jsonrpc_reply(request_id, {"tools": _remote_tool_definitions()})
    if method == "resources/list":
        return _jsonrpc_reply(request_id, {"resources": skill_registry.list_resources()})
    if method == "resources/read":
        uri = params.get("uri")
        try:
            return _jsonrpc_reply(request_id, {"contents": [skill_registry.read_resource(uri)]})
        except (ValueError, FileNotFoundError) as exc:
            return _jsonrpc_reply(request_id, error={"code": -32602, "message": str(exc)})
    if method == "prompts/list":
        return _jsonrpc_reply(request_id, {"prompts": skill_registry.list_prompts()})
    if method == "prompts/get":
        name = params.get("name")
        try:
            return _jsonrpc_reply(request_id, skill_registry.get_prompt(name))
        except (ValueError, FileNotFoundError) as exc:
            return _jsonrpc_reply(request_id, error={"code": -32602, "message": str(exc)})
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(name, str) or not isinstance(arguments, dict):
            return _jsonrpc_reply(request_id, error={"code": -32602, "message": "Invalid tools/call parameters."})
        try:
            result = invoke_remote_tool(name, arguments)
            content = json.dumps(result, ensure_ascii=False)
            return _jsonrpc_reply(request_id, {"content": [{"type": "text", "text": content}], "structuredContent": result, "isError": False})
        except HTTPException as exc:
            return _jsonrpc_reply(request_id, {"content": [{"type": "text", "text": str(exc.detail)}], "isError": True})
    if request_id is None:
        return None
    return _jsonrpc_reply(request_id, error={"code": -32601, "message": f"Method not found: {method}"})


app = FastAPI(title=APP_NAME, version=__version__, docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(oauth_server.router)


@app.middleware("http")
async def security_headers(request: FastAPIRequest, call_next):
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > MAX_REQUEST_BYTES:
                return JSONResponse({"detail": "Request body is too large."}, status_code=413)
        except ValueError:
            return JSONResponse({"detail": "Invalid content length."}, status_code=400)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; base-uri 'self'; frame-ancestors 'none'; "
        "form-action 'self'; object-src 'none'; script-src 'self'; "
        "style-src 'self'; img-src 'self' data:; connect-src 'self'"
    )
    return response


@app.get("/api/health")
async def health():
    password, secret = _config()
    return {
        "status": "ok",
        "version": __version__,
        "configured": len(password) >= 14 and len(secret) >= 32,
        "mcp_enabled": oauth_server.is_ready(),
        "oauth": {"ready": oauth_server.is_ready(), "persistent_state_confirmed": oauth_server.is_ready()},
    }


@app.post("/api/login")
async def login(request: FastAPIRequest):
    password, secret = _require_ui_config()
    _check_same_origin(request)
    client_key = request.client.host if request.client else "unknown"
    _check_login_rate(client_key)
    body = await request.json()
    supplied = body.get("password") if isinstance(body, dict) else None
    if not isinstance(supplied, str) or not hmac.compare_digest(supplied, password):
        raise HTTPException(status_code=401, detail="Incorrect password.")
    LOGIN_ATTEMPTS.pop(client_key, None)
    response = JSONResponse({"authenticated": True})
    response.set_cookie(
        SESSION_COOKIE,
        create_session(secret),
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        secure=_env_bool("COOKIE_SECURE", True),
        samesite="strict",
        path="/",
    )
    return response


@app.post("/api/logout")
async def logout(request: FastAPIRequest):
    _check_same_origin(request)
    response = JSONResponse({"authenticated": False})
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, secure=_env_bool("COOKIE_SECURE", True), samesite="strict")
    return response


@app.get("/api/me")
async def me(request: FastAPIRequest):
    _require_ui_session(request)
    return {"authenticated": True, "version": __version__}


@app.get("/api/workspaces")
async def workspaces(request: FastAPIRequest):
    _require_ui_session(request)
    return {"workspaces": list_workspaces()}


@app.post("/api/github/repos")
async def github_repositories(request: FastAPIRequest):
    _require_ui_session(request)
    _check_same_origin(request)
    body = await request.json()
    token = body.get("token") if isinstance(body, dict) else None
    return {"repositories": await run_in_threadpool(list_github_repositories, token or "")}


@app.post("/api/workspaces")
async def add_workspace(request: FastAPIRequest):
    _require_ui_session(request)
    _check_same_origin(request)
    body = await request.json()
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Invalid request.")
    return await run_in_threadpool(
        import_github_repository,
        body.get("owner", ""),
        body.get("repo", ""),
        body.get("ref"),
        body.get("token"),
    )


@app.get("/api/onedrive/status")
async def onedrive_status(request: FastAPIRequest):
    _require_ui_session(request)
    return await run_in_threadpool(onedrive_store.onedrive_status)


@app.post("/api/onedrive/verify")
async def onedrive_verify(request: FastAPIRequest):
    _require_ui_session(request)
    _check_same_origin(request)

    def verify_storage() -> dict[str, Any]:
        store = onedrive_store._client()
        status = store.status()
        structure = store.ensure_structure()
        marker_path = "system/verify-" + secrets.token_urlsafe(12) + ".json"
        marker = secrets.token_urlsafe(32).encode("utf-8")
        try:
            store.write_file(marker_path, marker, create_only=True)
            if not hmac.compare_digest(store.read_file(marker_path), marker):
                raise HTTPException(status_code=503, detail="OneDrive encrypted storage round-trip failed.")
        finally:
            try:
                store.delete_file(marker_path)
            except ValueError:
                pass

        check_id = uuid.uuid4().hex
        with closing(oauth_server._connect()) as database:
            database.execute("CREATE TABLE IF NOT EXISTS cis_storage_verification (id TEXT PRIMARY KEY, checked_at INTEGER NOT NULL)")
            database.execute("INSERT INTO cis_storage_verification VALUES (?, ?)", (check_id, int(time.time())))
        with closing(oauth_server._connect()) as database:
            found = database.execute("SELECT id FROM cis_storage_verification WHERE id = ?", (check_id,)).fetchone()
            if found is None:
                raise HTTPException(status_code=503, detail="Encrypted OAuth state did not survive a OneDrive database reopen.")
            database.execute("DELETE FROM cis_storage_verification WHERE id = ?", (check_id,))

        project = "cis-storage-verification"
        saved = memory_store.MemoryStore().save(
            "Temporary CIS OneDrive storage verification record.",
            category="handover", project=project, importance=1, source="installer verification",
        )
        found_memory = memory_store.MemoryStore().search("temporary CIS OneDrive storage verification", project=project)
        if not any(item["memory_id"] == saved["memory_id"] for item in found_memory["memories"]):
            raise HTTPException(status_code=503, detail="Encrypted OneDrive memory did not survive a database reopen.")
        memory_store.MemoryStore().delete(saved["memory_id"])
        memory_stats = memory_store.MemoryStore().stats()
        if not memory_stats.get("encrypted"):
            raise HTTPException(status_code=503, detail="Memory database is not using encrypted OneDrive persistence.")

        return {
            "verified": True,
            "account": status["account"],
            "app_folder": structure["folder"],
            "folders_created": structure["created"],
            "oauth_database": "encrypted OneDrive SQLite round-trip passed",
            "memory_database": "encrypted OneDrive SQLite round-trip passed",
            "temporary_file": "written, read and deleted",
        }

    return await run_in_threadpool(verify_storage)


@app.get("/api/tools")
async def tools(request: FastAPIRequest):
    _require_ui_session(request)
    return {"tools": _remote_tool_definitions(), "disabled": sorted(DISABLED_REMOTE_TOOLS)}


@app.get("/api/skills")
async def skills(request: FastAPIRequest):
    _require_ui_session(request)
    return {"skills": skill_registry.list_skills()}


@app.get("/api/skills/{skill_name}")
async def skill_detail(skill_name: str, request: FastAPIRequest):
    _require_ui_session(request)
    try:
        return skill_registry.get_skill(skill_name)
    except (ValueError, FileNotFoundError):
        raise HTTPException(status_code=404, detail="Skill not found.")


@app.post("/api/tools/call")
async def tool_call(request: FastAPIRequest):
    _require_ui_session(request)
    _check_same_origin(request)
    body = await request.json()
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Invalid request.")
    name = body.get("name")
    arguments = body.get("arguments") or {}
    if not isinstance(name, str) or not isinstance(arguments, dict):
        raise HTTPException(status_code=400, detail="Tool name and arguments are required.")
    result = await run_in_threadpool(invoke_remote_tool, name, arguments)
    return {"result": result}


@app.post("/mcp")
async def mcp_endpoint(request: FastAPIRequest):
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        raise HTTPException(status_code=415, detail="MCP requests must use application/json.")
    accept = request.headers.get("accept", "")
    if "*/*" not in accept and not all(kind in accept for kind in ("application/json", "text/event-stream")):
        raise HTTPException(status_code=406, detail="MCP clients must accept both application/json and text/event-stream.")
    try:
        message = await request.json()
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid JSON-RPC request.")
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        raise HTTPException(status_code=400, detail="Expected one JSON-RPC 2.0 message.")

    # Discovery and static skill resources are public. Every actual tool invocation
    # requires OAuth; the result metadata triggers ChatGPT's per-tool linking UI.
    if message.get("method") == "tools/call":
        try:
            _require_mcp_oauth(request)
        except HTTPException as exc:
            if exc.status_code != 401:
                raise
            metadata = os.environ.get("PUBLIC_ORIGIN", "").rstrip("/") + "/.well-known/oauth-protected-resource"
            description = "OAuth access token is required." if "required" in str(exc.detail) else "OAuth access token is invalid or expired."
            challenge = f'Bearer resource_metadata="{metadata}", scope="cis:tools", error="invalid_token", error_description="{description}"'
            result = {
                "content": [{"type": "text", "text": "Authentication required: " + description}],
                "_meta": {"mcp/www_authenticate": [challenge]},
                "isError": True,
            }
            return JSONResponse(_jsonrpc_reply(message.get("id"), result=result))

    response = await run_in_threadpool(_mcp_handle, message)
    if response is None:
        return Response(status_code=202)
    return JSONResponse(response)


@app.get("/")
async def index():
    return FileResponse(WEB_DIR / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/manifest.webmanifest")
async def manifest():
    return FileResponse(WEB_DIR / "manifest.webmanifest", media_type="application/manifest+json", headers={"Cache-Control": "no-cache"})


@app.get("/sw.js")
async def service_worker():
    return FileResponse(WEB_DIR / "sw.js", media_type="application/javascript", headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})


app.mount("/assets", StaticFiles(directory=WEB_DIR / "assets"), name="assets")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("code_intelligence_mcp.cloud:app", host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
