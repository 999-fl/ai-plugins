"""Microsoft Graph OneDrive app-folder storage with encrypted token rollover.

The bootstrap refresh token is supplied as an Azure Container App secret. Microsoft
does not revoke an old refresh token merely because it was exchanged; this bootstrap
credential is redeemed on each process start, then the newest rotated refresh token is
loaded from an encrypted file in the OneDrive app folder. If the bootstrap token is
revoked or inactive for its lifetime, the owner must reconnect through the installer.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import sqlite3
import threading
import time
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import quote, urlsplit

import httpx
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

GRAPH = "https://graph.microsoft.com/v1.0"
AUTHORITY = "https://login.microsoftonline.com/common"
SCOPES = "offline_access Files.ReadWrite.AppFolder User.Read"
TOKEN_STATE_FILE = "cis-oauth-state.enc"
MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_LIST_ITEMS = 500
_DB_LOCKS: dict[str, threading.Lock] = {}
_DB_LOCKS_GUARD = threading.Lock()


class OneDriveError(ValueError):
    """Safe, user-facing OneDrive operation error."""


def _safe_path(value: str) -> str:
    if not isinstance(value, str) or not value or len(value) > 1024 or "\\" in value:
        raise ValueError("A relative OneDrive app-folder path is required.")
    path = PurePosixPath(value)
    if not path.parts or path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise ValueError("OneDrive path traversal is not allowed.")
    if any(":" in part or part.startswith(".") for part in path.parts):
        raise ValueError("OneDrive path contains a reserved segment.")
    return path.as_posix()


def _encoded_path(value: str) -> str:
    return "/".join(quote(part, safe="") for part in _safe_path(value).split("/"))


class _SyncedSQLite:
    def __init__(self, connection: sqlite3.Connection, store: OneDriveAppFolder,
                 remote_path: str, local_path: Path, purpose: str, lock: threading.Lock):
        object.__setattr__(self, "_connection", connection)
        object.__setattr__(self, "_store", store)
        object.__setattr__(self, "_remote_path", remote_path)
        object.__setattr__(self, "_local_path", local_path)
        object.__setattr__(self, "_purpose", purpose)
        object.__setattr__(self, "_lock", lock)
        object.__setattr__(self, "_closed", False)

    def __getattr__(self, name: str):
        return getattr(self._connection, name)

    def __setattr__(self, name: str, value: Any):
        if name.startswith("_"):
            object.__setattr__(self, name, value)
        else:
            setattr(self._connection, name, value)

    def close(self) -> None:
        if self._closed:
            return
        try:
            self._connection.commit()
            self._connection.close()
            encrypted = self._store.encrypt_blob(self._local_path.read_bytes(), self._purpose)
            self._store.write_file(self._remote_path, encrypted)
        finally:
            self._local_path.unlink(missing_ok=True)
            object.__setattr__(self, "_closed", True)
            self._lock.release()

    def abort(self) -> None:
        if self._closed:
            return
        try:
            self._connection.rollback()
            self._connection.close()
        finally:
            self._local_path.unlink(missing_ok=True)
            object.__setattr__(self, "_closed", True)
            self._lock.release()


class OneDriveAppFolder:
    def __init__(self, *, client_id: str | None = None, bootstrap_refresh_token: str | None = None,
                 app_secret: str | None = None, timeout: float = 20.0):
        self.client_id = client_id or os.environ.get("ONEDRIVE_CLIENT_ID", "")
        self.bootstrap = bootstrap_refresh_token or os.environ.get("ONEDRIVE_BOOTSTRAP_REFRESH_TOKEN", "")
        self.secret = app_secret or os.environ.get("APP_SECRET", "")
        if not self.client_id or not self.bootstrap or len(self.secret) < 32:
            raise OneDriveError("OneDrive is not connected. Configure the app registration and bootstrap credential.")
        self.timeout = timeout
        self._access_token = ""
        self._access_expiry = 0
        self._refresh_token = ""
        self._account: dict[str, Any] | None = None
        self._token_lock = threading.Lock()

    def _key(self) -> bytes:
        return hashlib.sha256(self.secret.encode("utf-8")).digest()

    def _encrypt(self, refresh_token: str) -> bytes:
        nonce = secrets.token_bytes(12)
        payload = json.dumps({"refresh_token": refresh_token, "updated_at": int(time.time())},
                             separators=(",", ":")).encode("utf-8")
        return b"CIS1" + nonce + AESGCM(self._key()).encrypt(nonce, payload, b"Code Intelligence Studio OneDrive token v1")

    def _decrypt(self, value: bytes) -> str:
        if not value.startswith(b"CIS1") or len(value) < 33:
            raise OneDriveError("The encrypted OneDrive token state has an unsupported format.")
        nonce = value[4:16]
        try:
            payload = AESGCM(self._key()).decrypt(nonce, value[16:], b"Code Intelligence Studio OneDrive token v1")
            data = json.loads(payload)
        except Exception as exc:
            raise OneDriveError("The encrypted OneDrive token state could not be authenticated.") from exc
        token = data.get("refresh_token") if isinstance(data, dict) else None
        if not isinstance(token, str) or not token:
            raise OneDriveError("The encrypted OneDrive token state is incomplete.")
        return token

    def _refresh(self, refresh_token: str) -> dict[str, Any]:
        url = AUTHORITY + "/oauth2/v2.0/token"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, data={
                    "client_id": self.client_id,
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                    "scope": SCOPES,
                })
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise OneDriveError("Microsoft sign-in could not refresh the OneDrive connection. Reconnect the account if it has expired.") from exc
        if not isinstance(data, dict) or not isinstance(data.get("access_token"), str):
            raise OneDriveError("Microsoft returned an incomplete OneDrive access-token response.")
        return data

    def _request(self, method: str, path: str, *, content: bytes | None = None,
                 json_body: dict[str, Any] | None = None, headers: dict[str, str] | None = None,
                 follow_redirects: bool = False) -> httpx.Response:
        target = path if path.startswith("https://") else GRAPH + path
        parsed = urlsplit(target)
        if parsed.scheme != "https" or parsed.hostname != "graph.microsoft.com":
            raise OneDriveError("Refusing an unexpected Microsoft Graph destination.")
        force_refresh = False
        for attempt in range(3):
            token = self.access_token(force_refresh=force_refresh)
            request_headers = {"Authorization": "Bearer " + token}
            request_headers.update(headers or {})
            try:
                with httpx.Client(timeout=self.timeout, follow_redirects=follow_redirects) as client:
                    response = client.request(method, target, content=content, json=json_body, headers=request_headers)
                if response.status_code == 401 and attempt == 0:
                    force_refresh = True
                    continue
                if response.status_code in {429, 503, 504} and attempt < 2:
                    retry_after = response.headers.get("Retry-After", "")
                    try:
                        delay = min(5.0, max(0.25, float(retry_after)))
                    except ValueError:
                        delay = 0.5 * (2 ** attempt)
                    time.sleep(delay)
                    continue
                if response.status_code == 507:
                    raise OneDriveError("The OneDrive account has insufficient storage quota.")
                if response.status_code == 401:
                    raise OneDriveError("Microsoft rejected the OneDrive access token. Reconnect the account.")
                if response.status_code == 403:
                    raise OneDriveError("The connected OneDrive account has not granted the required app-folder permission.")
                if response.status_code >= 400:
                    raise OneDriveError(f"Microsoft Graph request failed with HTTP {response.status_code}.")
                return response
            except OneDriveError:
                raise
            except httpx.HTTPError as exc:
                if attempt == 2:
                    raise OneDriveError(f"Microsoft Graph request failed: {type(exc).__name__}.") from exc
                time.sleep(0.5 * (2 ** attempt))
        raise OneDriveError("Microsoft Graph request failed after bounded retries.")

    def _load_saved_refresh(self, bootstrap_access: str) -> str | None:
        path = GRAPH + "/me/drive/special/approot:/" + TOKEN_STATE_FILE + ":/content"
        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=True) as client:
                response = client.get(path, headers={"Authorization": "Bearer " + bootstrap_access})
            if response.status_code == 404:
                return None
            if response.status_code >= 400:
                raise OneDriveError(f"Could not read encrypted OneDrive token state (HTTP {response.status_code}).")
            return self._decrypt(response.content)
        except OneDriveError:
            raise
        except httpx.HTTPError as exc:
            raise OneDriveError("Could not retrieve encrypted OneDrive token state.") from exc

    def _save_refresh(self, access_token: str, refresh_token: str) -> None:
        path = GRAPH + "/me/drive/special/approot:/" + TOKEN_STATE_FILE + ":/content"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.put(path, content=self._encrypt(refresh_token),
                                      headers={"Authorization": "Bearer " + access_token,
                                               "Content-Type": "application/octet-stream"})
            if response.status_code >= 400:
                raise OneDriveError(f"Could not persist encrypted OneDrive token state (HTTP {response.status_code}).")
        except OneDriveError:
            raise
        except httpx.HTTPError as exc:
            raise OneDriveError("Could not persist encrypted OneDrive token state.") from exc

    def access_token(self, force_refresh: bool = False) -> str:
        with self._token_lock:
            if self._access_token and not force_refresh and time.time() < self._access_expiry - 120:
                return self._access_token
            if self._refresh_token:
                try:
                    data = self._refresh(self._refresh_token)
                    active = self._refresh_token
                except OneDriveError:
                    # Recover with the separately stored bootstrap credential if
                    # the rotated token was revoked or otherwise invalidated.
                    data = self._refresh(self.bootstrap)
                    active = self.bootstrap
            else:
                # A cold start uses the bootstrap token once to access the app
                # folder and retrieve the latest rotated refresh token.
                bootstrap = self._refresh(self.bootstrap)
                saved = self._load_saved_refresh(bootstrap["access_token"])
                active = saved or self.bootstrap
                if saved:
                    try:
                        data = self._refresh(saved)
                    except OneDriveError:
                        data = bootstrap
                        active = self.bootstrap
                else:
                    data = bootstrap
                    active = self.bootstrap
            refresh = data.get("refresh_token") or active
            self._save_refresh(data["access_token"], refresh)
            self._access_token = data["access_token"]
            self._access_expiry = int(time.time()) + int(data.get("expires_in", 3600))
            self._refresh_token = refresh
            return self._access_token

    def account(self) -> dict[str, Any]:
        if self._account is None:
            data = self._request("GET", "/me?$select=id,displayName,userPrincipalName,mail").json()
            self._account = {key: data.get(key) for key in ("id", "displayName", "userPrincipalName", "mail")}
        return self._account

    def ensure_structure(self) -> dict[str, Any]:
        required = ["system", "memory", "projects", "skills", "knowledge", "backups", "trash"]
        response = self._request("GET", "/me/drive/special/approot/children?$select=name,folder")
        existing = {item.get("name") for item in response.json().get("value", []) if isinstance(item, dict)}
        created = []
        for name in required:
            if name in existing:
                continue
            try:
                self._request("POST", "/me/drive/special/approot/children", json_body={
                    "name": name, "folder": {},
                    "@microsoft.graph.conflictBehavior": "fail",
                })
                created.append(name)
            except OneDriveError as exc:
                if "HTTP 409" not in str(exc):
                    raise
        return {"folder": "Apps/Code Intelligence Studio", "created": created,
                "existing": sorted(existing), "account": self.account()}

    def read_file(self, relative_path: str) -> bytes:
        path = _encoded_path(relative_path)
        response = self._request("GET", f"/me/drive/special/approot:/{path}:/content", follow_redirects=True)
        if len(response.content) > MAX_FILE_BYTES:
            raise OneDriveError("OneDrive file exceeds the 50 MB read limit.")
        return response.content

    def write_file(self, relative_path: str, content: bytes, *, if_match: str | None = None,
                   create_only: bool = False) -> dict[str, Any]:
        if not isinstance(content, bytes) or len(content) > MAX_FILE_BYTES:
            raise ValueError("OneDrive file content must be bytes up to 50 MB.")
        relative = _safe_path(relative_path)
        parent = PurePosixPath(relative).parent
        if str(parent) != ".":
            self.ensure_folder(parent.as_posix())
        headers = {"Content-Type": "application/octet-stream"}
        if create_only:
            headers["If-None-Match"] = "*"
        elif if_match:
            headers["If-Match"] = if_match
        response = self._request("PUT", f"/me/drive/special/approot:/{_encoded_path(relative)}:/content",
                                 content=content, headers=headers)
        item = response.json()
        return {"path": relative, "id": item.get("id"), "etag": item.get("eTag"),
                "size": item.get("size"), "saved": True}

    def ensure_folder(self, relative_path: str) -> dict[str, Any]:
        path = _safe_path(relative_path)
        current = ""
        for part in path.split("/"):
            current = f"{current}/{part}".strip("/")
            try:
                self._request("GET", f"/me/drive/special/approot:/{_encoded_path(current)}")
            except OneDriveError as exc:
                if "HTTP 404" not in str(exc):
                    raise
                parent = PurePosixPath(current).parent
                children = "/me/drive/special/approot/children" if str(parent) == "." else f"/me/drive/special/approot:/{_encoded_path(parent.as_posix())}:/children"
                try:
                    self._request("POST", children, json_body={
                        "name": part, "folder": {}, "@microsoft.graph.conflictBehavior": "fail"
                    })
                except OneDriveError as create_error:
                    if "HTTP 409" not in str(create_error):
                        raise
        return {"folder": path, "created_or_verified": True}

    def list_folder(self, relative_path: str = "") -> dict[str, Any]:
        if relative_path:
            path = "/me/drive/special/approot:/" + _encoded_path(relative_path) + ":/children"
        else:
            path = "/me/drive/special/approot/children"
        items: list[dict[str, Any]] = []
        while path and len(items) < MAX_LIST_ITEMS:
            response = self._request("GET", path)
            data = response.json()
            page = data.get("value", []) if isinstance(data, dict) else []
            items.extend(x for x in page if isinstance(x, dict))
            next_link = data.get("@odata.nextLink") if isinstance(data, dict) else None
            if next_link:
                parsed = urlsplit(next_link)
                if parsed.scheme != "https" or parsed.hostname != "graph.microsoft.com" or not parsed.path.startswith("/v1.0/me/drive/special/approot"):
                    raise OneDriveError("Microsoft Graph returned an unexpected pagination URL.")
                path = next_link
            else:
                path = ""
        truncated = bool(path) or len(items) > MAX_LIST_ITEMS
        return {"items": [{"id": x.get("id"), "name": x.get("name"), "size": x.get("size"),
                           "etag": x.get("eTag"), "is_folder": "folder" in x}
                          for x in items[:MAX_LIST_ITEMS]],
                "count": min(len(items), MAX_LIST_ITEMS), "truncated": truncated}

    def delete_file(self, relative_path: str, *, if_match: str | None = None) -> dict[str, Any]:
        headers = {"If-Match": if_match} if if_match else None
        try:
            self._request("DELETE", f"/me/drive/special/approot:/{_encoded_path(relative_path)}", headers=headers)
        except OneDriveError as exc:
            if "HTTP 404" not in str(exc):
                raise
        return {"path": _safe_path(relative_path), "deleted": True}

    def encrypt_blob(self, value: bytes, purpose: str) -> bytes:
        if not isinstance(value, bytes) or len(value) > MAX_FILE_BYTES:
            raise ValueError("Encrypted OneDrive state must be bytes up to 50 MB.")
        nonce = secrets.token_bytes(12)
        aad = ("Code Intelligence Studio:" + purpose).encode("utf-8")
        return b"CISB1" + nonce + AESGCM(self._key()).encrypt(nonce, value, aad)

    def decrypt_blob(self, value: bytes, purpose: str) -> bytes:
        if not value.startswith(b"CISB1") or len(value) < 34:
            raise OneDriveError("Encrypted OneDrive state has an invalid format.")
        aad = ("Code Intelligence Studio:" + purpose).encode("utf-8")
        try:
            return AESGCM(self._key()).decrypt(value[5:17], value[17:], aad)
        except Exception as exc:
            raise OneDriveError("Encrypted OneDrive state failed authentication.") from exc

    def open_sqlite(self, relative_path: str, local_path: str | os.PathLike[str], purpose: str,
                    timeout: float = 5.0):
        relative = _safe_path(relative_path)
        with _DB_LOCKS_GUARD:
            lock = _DB_LOCKS.setdefault(relative, threading.Lock())
        lock.acquire()
        path = Path(local_path).expanduser().resolve()
        try:
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            try:
                encrypted = self.read_file(relative)
            except OneDriveError as exc:
                if "HTTP 404" not in str(exc):
                    raise
                encrypted = b""
            path.unlink(missing_ok=True)
            if encrypted:
                path.write_bytes(self.decrypt_blob(encrypted, purpose))
            connection = sqlite3.connect(path, timeout=timeout)
            connection.execute("PRAGMA journal_mode=DELETE")
            connection.execute("PRAGMA synchronous=FULL")
            try:
                path.chmod(0o600)
            except OSError:
                pass
            return _SyncedSQLite(connection, self, relative, path, purpose, lock)
        except Exception:
            path.unlink(missing_ok=True)
            lock.release()
            raise

    def status(self) -> dict[str, Any]:
        return {"connected": True, "account": self.account(),
                "storage": "Microsoft Graph OneDrive app folder",
                "bootstrap_secret_configured": bool(self.bootstrap),
                "encrypted_token_state": "Apps/" + TOKEN_STATE_FILE}


_CLIENT: OneDriveAppFolder | None = None


def _client() -> OneDriveAppFolder:
    global _CLIENT
    if _CLIENT is None:
        _CLIENT = OneDriveAppFolder()
    return _CLIENT


def onedrive_status() -> dict[str, Any]:
    return _client().status()


def onedrive_ensure_structure() -> dict[str, Any]:
    return _client().ensure_structure()


def onedrive_list_files(path: str = "") -> dict[str, Any]:
    return _client().list_folder(path)


def onedrive_read_file(path: str) -> dict[str, Any]:
    content = _client().read_file(path)
    if len(content) > 1_000_000:
        raise ValueError("Text file exceeds the 1 MB MCP read limit.")
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("The requested OneDrive item is not UTF-8 text.") from exc
    return {"path": _safe_path(path), "content": text, "bytes": len(content)}


def onedrive_write_file(path: str, content: str, expected_etag: str | None = None,
                        create_only: bool = False) -> dict[str, Any]:
    if not isinstance(content, str) or len(content.encode("utf-8")) > 1_000_000:
        raise ValueError("Text content must be UTF-8 and at most 1 MB.")
    return _client().write_file(_safe_path(path), content.encode("utf-8"),
                                if_match=expected_etag, create_only=create_only)


def onedrive_delete_file(path: str, expected_etag: str | None = None) -> dict[str, Any]:
    return _client().delete_file(_safe_path(path), if_match=expected_etag)


TOOL_FUNCTIONS = {
    "onedrive_status": onedrive_status,
    "onedrive_ensure_structure": onedrive_ensure_structure,
    "onedrive_list_files": onedrive_list_files,
    "onedrive_read_file": onedrive_read_file,
    "onedrive_write_file": onedrive_write_file,
    "onedrive_delete_file": onedrive_delete_file,
}
TOOL_SCHEMAS = {
    "onedrive_status": {},
    "onedrive_ensure_structure": {},
    "onedrive_list_files": {"path": {"type": "string"}},
    "onedrive_read_file": {"path": {"type": "string"}},
    "onedrive_write_file": {"path": {"type": "string"}, "content": {"type": "string"},
                            "expected_etag": {"type": "string"}, "create_only": {"type": "boolean"}},
    "onedrive_delete_file": {"path": {"type": "string"}, "expected_etag": {"type": "string"}},
}
TOOL_DESCRIPTIONS = {
    "onedrive_status": "Check the connected Microsoft account and CIS OneDrive app-folder status without exposing tokens.",
    "onedrive_ensure_structure": "Create or verify the standard Code Intelligence Studio folder structure inside the app-specific OneDrive folder.",
    "onedrive_list_files": "List bounded metadata for files and folders inside the CIS OneDrive app folder.",
    "onedrive_read_file": "Read a UTF-8 text file from the CIS OneDrive app folder, bounded to 1 MB.",
    "onedrive_write_file": "Write a UTF-8 text file to the CIS OneDrive app folder; use expected_etag for conditional updates or create_only for new files.",
    "onedrive_delete_file": "Delete a file inside the CIS OneDrive app folder, optionally guarded by its expected ETag.",
}


TOOL_REQUIRED = {
    "onedrive_status": [],
    "onedrive_ensure_structure": [],
    "onedrive_list_files": [],
    "onedrive_read_file": ["path"],
    "onedrive_write_file": ["path", "content"],
    "onedrive_delete_file": ["path"],
}


def list_tools() -> list[dict[str, Any]]:
    return [{"name": name, "description": TOOL_DESCRIPTIONS[name],
             "inputSchema": {"type": "object", "properties": TOOL_SCHEMAS[name],
                             "required": TOOL_REQUIRED[name]}}
            for name in TOOL_FUNCTIONS]


def call_tool(name: str, arguments: dict[str, Any] | None = None) -> Any:
    if name not in TOOL_FUNCTIONS:
        raise ValueError(f"Unknown OneDrive tool: {name}")
    return TOOL_FUNCTIONS[name](**(arguments or {}))
