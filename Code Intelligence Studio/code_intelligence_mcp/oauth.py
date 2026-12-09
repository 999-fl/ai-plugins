"""Single-owner OAuth 2.1 authorization server for the remote MCP endpoint.

Supports DCR public clients, authorization-code + PKCE S256, resource binding,
short-lived HS256 access tokens and rotating refresh tokens. OAuth state must live on
a persistent volume; cloud routes fail closed unless the operator explicitly confirms
that the configured database survives replica replacement and scale-to-zero.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import httpx
import json
import os
import re
import secrets
import sqlite3
import tempfile
import time
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any

from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

router = APIRouter()
SCOPE = "cis:tools"
OFFLINE_SCOPE = "offline_access"
TOKEN_SCOPES = SCOPE + " " + OFFLINE_SCOPE
CIMD_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
CIMD_CACHE_TTL = 300
ACCESS_TTL = 600
CODE_TTL = 300
REFRESH_TTL = 60 * 60 * 24 * 30
MAX_FORM_BYTES = 16_384
AUTH_ATTEMPTS: dict[str, list[float]] = {}


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _origin() -> str:
    value = os.environ.get("PUBLIC_ORIGIN", "").strip().rstrip("/")
    parsed = urlsplit(value)
    if not value or parsed.scheme != "https" or not parsed.netloc or parsed.path or parsed.query or parsed.fragment:
        raise HTTPException(status_code=503, detail="PUBLIC_ORIGIN must be the canonical HTTPS origin.")
    return value


def _secret() -> str:
    value = os.environ.get("APP_SECRET", "")
    if len(value) < 32:
        raise HTTPException(status_code=503, detail="OAuth signing secret is not configured.")
    return value


def _db_path() -> Path:
    base = Path(os.environ.get("CODE_INTELLIGENCE_DATA_DIR", "/data")).expanduser().resolve()
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = Path(os.environ.get("CODE_INTELLIGENCE_OAUTH_DB", str(base / "oauth.sqlite3"))).expanduser().resolve()
    if not path.is_relative_to(base):
        raise HTTPException(status_code=503, detail="OAuth database must be inside the configured private data directory.")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def is_ready() -> bool:
    if (
        os.environ.get("CODE_INTELLIGENCE_OAUTH_STATE_PERSISTENT", "").strip().lower() != "true"
        or len(os.environ.get("APP_SECRET", "")) < 32
        or not os.environ.get("ONEDRIVE_CLIENT_ID")
        or not os.environ.get("ONEDRIVE_BOOTSTRAP_REFRESH_TOKEN")
        or bool(os.environ.get("CODE_INTELLIGENCE_OAUTH_DB"))
    ):
        return False
    try:
        _origin()
        return True
    except (HTTPException, OSError):
        return False


def _open_sqlite(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=10000")
    connection.execute("PRAGMA journal_mode=DELETE")
    connection.execute("PRAGMA synchronous=FULL")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return connection


def _connect():
    # Explicit database paths are reserved for local development and tests.
    # Deployed instances use the shared encrypted OneDrive SQLite adapter.
    if os.environ.get("CODE_INTELLIGENCE_OAUTH_DB"):
        connection = _open_sqlite(_db_path())
    elif os.environ.get("ONEDRIVE_CLIENT_ID") and os.environ.get("ONEDRIVE_BOOTSTRAP_REFRESH_TOKEN"):
        from . import onedrive as onedrive_store
        store = onedrive_store._client()
        store.ensure_folder("system")
        path = Path(tempfile.gettempdir()) / ("cis-oauth-" + hashlib.sha256(_origin().encode()).hexdigest()[:16] + ".sqlite3")
        connection = store.open_sqlite("system/oauth-state.sqlite3.enc", path, "oauth-database-v1", timeout=10)
        connection.row_factory = sqlite3.Row
    else:
        connection = _open_sqlite(_db_path())
    _initialize_schema(connection)
    return connection


def _initialize_schema(connection: Any) -> None:
    connection.executescript("""
        CREATE TABLE IF NOT EXISTS oauth_clients (
            client_id TEXT PRIMARY KEY,
            client_name TEXT NOT NULL,
            redirect_uris TEXT NOT NULL,
            created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS oauth_requests (
            request_id TEXT PRIMARY KEY,
            client_id TEXT NOT NULL,
            redirect_uri TEXT NOT NULL,
            state TEXT NOT NULL,
            scope TEXT NOT NULL,
            resource TEXT NOT NULL,
            code_challenge TEXT NOT NULL,
            csrf_hash TEXT NOT NULL,
            expires_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS oauth_codes (
            code_hash TEXT PRIMARY KEY,
            client_id TEXT NOT NULL,
            redirect_uri TEXT NOT NULL,
            scope TEXT NOT NULL,
            resource TEXT NOT NULL,
            code_challenge TEXT NOT NULL,
            expires_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS oauth_refresh_tokens (
            token_hash TEXT PRIMARY KEY,
            client_id TEXT NOT NULL,
            scope TEXT NOT NULL,
            resource TEXT NOT NULL,
            family_id TEXT NOT NULL,
            expires_at INTEGER NOT NULL
        );
    """)
    now = int(time.time())
    connection.execute("DELETE FROM oauth_requests WHERE expires_at < ?", (now,))
    connection.execute("DELETE FROM oauth_codes WHERE expires_at < ?", (now,))
    connection.execute("DELETE FROM oauth_refresh_tokens WHERE expires_at < ?", (now,))


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _allowed_redirect(uri: str) -> bool:
    parsed = urlsplit(uri)
    if parsed.scheme != "https" or parsed.username or parsed.password or parsed.fragment:
        return False
    if parsed.hostname != "chatgpt.com" or parsed.port not in (None, 443):
        return False
    return parsed.path == "/connector_platform_oauth_redirect" or bool(
        re.fullmatch(r"/connector/oauth/[A-Za-z0-9_-]{8,128}", parsed.path)
    )


def _cimd_client(client_id: str) -> dict[str, Any]:
    if len(client_id) > 2048:
        raise HTTPException(status_code=400, detail="Invalid OAuth client metadata URL.")
    parsed = urlsplit(client_id)
    allowed_path = parsed.path == "/oauth/client.json" or bool(
        re.fullmatch(r"/oauth/[A-Za-z0-9_-]{8,128}/client.json", parsed.path)
    )
    if (parsed.scheme != "https" or parsed.hostname != "chatgpt.com" or parsed.port not in (None, 443)
            or parsed.username or parsed.password or parsed.query or parsed.fragment or not allowed_path):
        raise HTTPException(status_code=400, detail="Only ChatGPT's documented CIMD URLs are accepted.")
    cached = CIMD_CACHE.get(client_id)
    if cached and cached[0] > time.monotonic():
        return cached[1]
    try:
        response = httpx.get(client_id, headers={"Accept": "application/json"},
                             timeout=5.0, follow_redirects=False)
        if response.status_code != 200 or len(response.content) > 16_384:
            raise ValueError("metadata response")
        metadata = response.json()
    except (httpx.HTTPError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="ChatGPT client metadata could not be retrieved.") from exc
    if not isinstance(metadata, dict):
        raise HTTPException(status_code=400, detail="ChatGPT client metadata must be a JSON object.")
    redirects = metadata.get("redirect_uris")
    methods = metadata.get("token_endpoint_auth_methods_supported")
    grants = metadata.get("grant_types")
    responses = metadata.get("response_types")
    if (metadata.get("client_id") != client_id
            or not isinstance(redirects, list) or not 1 <= len(redirects) <= 5
            or not all(isinstance(uri, str) and _allowed_redirect(uri) for uri in redirects)
            or not isinstance(methods, list) or "none" not in methods
            or not isinstance(grants, list) or "authorization_code" not in grants
            or not isinstance(responses, list) or "code" not in responses):
        raise HTTPException(status_code=400, detail="ChatGPT client metadata does not meet the supported public-client contract.")
    client = {
        "client_id": client_id,
        "client_name": str(metadata.get("client_name") or "ChatGPT")[:120],
        "redirect_uris": json.dumps(redirects),
        "created_at": 0,
    }
    CIMD_CACHE[client_id] = (time.monotonic() + CIMD_CACHE_TTL, client)
    return client


def _client(client_id: str) -> Any:
    if client_id.startswith("https://chatgpt.com/oauth/"):
        return _cimd_client(client_id)
    with closing(_connect()) as db:
        row = db.execute("SELECT * FROM oauth_clients WHERE client_id = ?", (client_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=400, detail="Unknown OAuth client.")
    return row


def _token(payload: dict[str, Any]) -> str:
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    body = _b64(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode())
    signing_input = f"{header}.{body}".encode("ascii")
    signature = hmac.new(_secret().encode(), signing_input, hashlib.sha256).digest()
    return f"{header}.{body}.{_b64(signature)}"


def verify_access_token(value: str, now: int | None = None) -> dict[str, Any]:
    try:
        header, body, signature = value.split(".")
        signing_input = f"{header}.{body}".encode("ascii")
        expected = hmac.new(_secret().encode(), signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _unb64(signature)):
            raise ValueError("signature")
        header_data = json.loads(_unb64(header))
        payload = json.loads(_unb64(body))
        current = int(time.time() if now is None else now)
        issuer = _origin()
        if header_data != {"alg": "HS256", "typ": "JWT"}:
            raise ValueError("algorithm")
        if payload.get("iss") != issuer or payload.get("aud") != issuer:
            raise ValueError("issuer or audience")
        if not isinstance(payload.get("exp"), int) or current >= payload["exp"]:
            raise ValueError("expired")
        if not isinstance(payload.get("nbf"), int) or current < payload["nbf"]:
            raise ValueError("not yet valid")
        if SCOPE not in str(payload.get("scope", "")).split():
            raise ValueError("scope")
        if payload.get("sub") != "owner":
            raise ValueError("subject")
        return payload
    except (ValueError, TypeError, KeyError, json.JSONDecodeError, HTTPException) as exc:
        raise HTTPException(status_code=401, detail="Invalid OAuth access token.") from exc


def _issue_access(client_id: str, scope: str, resource: str) -> str:
    now = int(time.time())
    return _token({
        "iss": _origin(), "aud": resource, "sub": "owner", "client_id": client_id,
        "scope": scope, "iat": now, "nbf": now, "exp": now + ACCESS_TTL,
        "jti": secrets.token_urlsafe(18),
    })


def _new_refresh(db: sqlite3.Connection, client_id: str, scope: str, resource: str, family_id: str | None = None) -> str:
    value = secrets.token_urlsafe(48)
    db.execute(
        "INSERT INTO oauth_refresh_tokens VALUES (?, ?, ?, ?, ?, ?)",
        (_hash(value), client_id, scope, resource, family_id or uuid.uuid4().hex, int(time.time()) + REFRESH_TTL),
    )
    return value


def _form(body: bytes) -> dict[str, str]:
    if len(body) > MAX_FORM_BYTES:
        raise HTTPException(status_code=413, detail="OAuth form is too large.")
    try:
        parsed = parse_qs(body.decode("utf-8"), keep_blank_values=True, strict_parsing=True)
        return {key: values[-1] for key, values in parsed.items() if values}
    except (UnicodeDecodeError, ValueError):
        raise HTTPException(status_code=400, detail="Malformed OAuth form.")


def _oauth_error(error: str, description: str, status: int = 400) -> JSONResponse:
    return JSONResponse({"error": error, "error_description": description}, status_code=status,
                        headers={"Cache-Control": "no-store", "Pragma": "no-cache"})


@router.get("/.well-known/oauth-protected-resource")
async def protected_resource_metadata():
    origin = _origin()
    return {
        "resource": origin,
        "authorization_servers": [origin],
        "scopes_supported": [SCOPE, OFFLINE_SCOPE],
        "resource_documentation": origin,
    }


@router.get("/.well-known/oauth-authorization-server")
async def authorization_server_metadata():
    origin = _origin()
    return {
        "issuer": origin,
        "authorization_response_iss_parameter_supported": True,
        "authorization_endpoint": origin + "/oauth2/authorize",
        "token_endpoint": origin + "/oauth2/token",
        "registration_endpoint": origin + "/oauth2/register",
        "revocation_endpoint": origin + "/oauth2/revoke",
        "token_endpoint_auth_methods_supported": ["none"],
                "grant_types_supported": ["authorization_code", "refresh_token"],
        "response_types_supported": ["code"],
        "code_challenge_methods_supported": ["S256"],
        "scopes_supported": [SCOPE, OFFLINE_SCOPE],
        "client_id_metadata_document_supported": True,
    }


@router.post("/oauth2/register")
async def register_client(request: Request):
    try:
        data = await request.json()
    except ValueError:
        return _oauth_error("invalid_client_metadata", "A JSON registration document is required.")
    if not isinstance(data, dict):
        return _oauth_error("invalid_client_metadata", "Registration document must be an object.")
    redirects = data.get("redirect_uris")
    if not isinstance(redirects, list) or not 1 <= len(redirects) <= 5 or not all(isinstance(x, str) and _allowed_redirect(x) for x in redirects):
        return _oauth_error("invalid_redirect_uri", "Only the documented ChatGPT HTTPS callback URLs are accepted.")
    if data.get("token_endpoint_auth_method", "none") != "none":
        return _oauth_error("invalid_client_metadata", "Only public clients using token_endpoint_auth_method=none are supported.")
    grants = data.get("grant_types", ["authorization_code", "refresh_token"])
    responses = data.get("response_types", ["code"])
    if not isinstance(grants, list) or set(grants) != {"authorization_code", "refresh_token"}:
        return _oauth_error("invalid_client_metadata", "Only authorization_code and refresh_token grants are supported.")
    if responses != ["code"]:
        return _oauth_error("invalid_client_metadata", "Only the authorization-code response type is supported.")
    client_id = "cis_" + secrets.token_urlsafe(32)
    name = str(data.get("client_name") or "ChatGPT")[:120]
    with closing(_connect()) as db:
        db.execute("INSERT INTO oauth_clients VALUES (?, ?, ?, ?)",
                   (client_id, name, json.dumps(redirects), int(time.time())))
    return JSONResponse({
        "client_id": client_id, "client_name": name, "redirect_uris": redirects,
        "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"],
        "token_endpoint_auth_method": "none", "client_id_issued_at": int(time.time()),
        "client_secret_expires_at": 0, "scope": TOKEN_SCOPES,
    }, status_code=201, headers={"Cache-Control": "no-store"})


@router.get("/oauth2/authorize")
async def authorize(request: Request):
    query = request.query_params
    client_id = query.get("client_id", "")
    redirect_uri = query.get("redirect_uri", "")
    state = query.get("state", "")
    trusted_redirect = False
    try:
        client = _client(client_id)
        redirects = json.loads(client["redirect_uris"])
        if redirect_uri not in redirects:
            raise HTTPException(status_code=400, detail="Redirect URI is not registered.")
        trusted_redirect = True
        if query.get("response_type") != "code":
            raise HTTPException(status_code=400, detail="Unsupported response type.")
        if query.get("code_challenge_method") != "S256":
            raise HTTPException(status_code=400, detail="PKCE S256 is required.")
        challenge = query.get("code_challenge", "")
        if not 43 <= len(challenge) <= 128:
            raise HTTPException(status_code=400, detail="Invalid PKCE challenge.")
        if query.get("resource") != _origin():
            raise HTTPException(status_code=400, detail="OAuth resource must match the canonical MCP origin.")
        scope = query.get("scope", "")
        requested_scopes = scope.split()
        if SCOPE not in requested_scopes or OFFLINE_SCOPE not in requested_scopes:
            raise HTTPException(status_code=400, detail="Both cis:tools and offline_access scopes are required.")
        if not state or len(state) > 1024:
            raise HTTPException(status_code=400, detail="OAuth state is required.")
        request_id = secrets.token_urlsafe(32)
        csrf = secrets.token_urlsafe(32)
        with closing(_connect()) as db:
            db.execute("INSERT INTO oauth_requests VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (request_id, client_id, redirect_uri, state, TOKEN_SCOPES, _origin(), challenge,
                        _hash(csrf), int(time.time()) + CODE_TTL))
        html = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Authorize Code Intelligence Studio</title><body><main><h1>Authorize Code Intelligence Studio</h1><p>ChatGPT is requesting access to your private engineering tools.</p><p><strong>Permission:</strong> {SCOPE} and {OFFLINE_SCOPE} (maintain your connection)</p><form method="post" action="/oauth2/authorize"><input type="hidden" name="request_id" value="{request_id}"><input type="hidden" name="csrf" value="{csrf}"><label>Service owner password <input type="password" name="password" required autocomplete="current-password"></label><button type="submit" name="approve" value="yes">Authorize</button><button type="submit" name="approve" value="no">Deny</button></form></main></body></html>"""
        return HTMLResponse(html, headers={"Cache-Control": "no-store", "Pragma": "no-cache"})
    except (HTTPException, ValueError, TypeError) as exc:
        detail = exc.detail if isinstance(exc, HTTPException) else "Invalid OAuth request."
        # Once both the client and callback have been validated, issuer errors
        # must return through that callback with state and iss (RFC 9207).
        if trusted_redirect and state and len(state) <= 1024:
            params = {"error": "invalid_request", "error_description": str(detail),
                      "state": state, "iss": _origin()}
            return RedirectResponse(
                redirect_uri + ("&" if "?" in redirect_uri else "?") + urlencode(params),
                status_code=302,
                headers={"Cache-Control": "no-store", "Pragma": "no-cache"},
            )
        return _oauth_error("invalid_request", str(detail))


@router.post("/oauth2/authorize")
async def authorize_submit(request: Request):
    body = _form(await request.body())
    request_id, csrf = body.get("request_id", ""), body.get("csrf", "")
    with closing(_connect()) as db:
        pending = db.execute("SELECT * FROM oauth_requests WHERE request_id = ?", (request_id,)).fetchone()
        if pending is None:
            return _oauth_error("invalid_request", "Authorization request expired or was already used.")
        if int(pending["expires_at"]) < int(time.time()):
            db.execute("DELETE FROM oauth_requests WHERE request_id = ?", (request_id,))
            params = {"error": "invalid_request", "error_description": "Authorization request expired.",
                      "state": pending["state"], "iss": _origin()}
            callback = pending["redirect_uri"]
            return RedirectResponse(callback + ("&" if "?" in callback else "?") + urlencode(params), status_code=302,
                                     headers={"Cache-Control": "no-store", "Pragma": "no-cache"})
        if not hmac.compare_digest(pending["csrf_hash"], _hash(csrf)):
            params = {"error": "invalid_request", "error_description": "Authorization form validation failed.",
                      "state": pending["state"], "iss": _origin()}
            callback = pending["redirect_uri"]
            return RedirectResponse(callback + ("&" if "?" in callback else "?") + urlencode(params), status_code=302,
                                     headers={"Cache-Control": "no-store", "Pragma": "no-cache"})
        db.execute("DELETE FROM oauth_requests WHERE request_id = ?", (request_id,))
    issuer = _origin()
    redirect_uri = pending["redirect_uri"]
    params = {"state": pending["state"], "iss": issuer}
    if body.get("approve") != "yes":
        params.update({"error": "access_denied", "error_description": "The service owner denied access."})
        return RedirectResponse(redirect_uri + ("&" if "?" in redirect_uri else "?") + urlencode(params), status_code=302)
    client_key = request.client.host if request.client else "unknown"
    now = time.monotonic()
    recent = [stamp for stamp in AUTH_ATTEMPTS.get(client_key, []) if now - stamp < 600]
    if len(recent) >= 6:
        params = {"error": "access_denied", "error_description": "Too many authentication attempts.",
                  "state": pending["state"], "iss": _origin()}
        return RedirectResponse(redirect_uri + ("&" if "?" in redirect_uri else "?") + urlencode(params), status_code=302)
    recent.append(now)
    AUTH_ATTEMPTS[client_key] = recent
    password = os.environ.get("APP_PASSWORD", "")
    supplied = body.get("password", "")
    if not password or not hmac.compare_digest(password, supplied):
        params = {"error": "access_denied", "error_description": "Owner authentication failed.",
                  "state": pending["state"], "iss": _origin()}
        return RedirectResponse(redirect_uri + ("&" if "?" in redirect_uri else "?") + urlencode(params), status_code=302)
    AUTH_ATTEMPTS.pop(client_key, None)
    code = secrets.token_urlsafe(40)
    with closing(_connect()) as db:
        db.execute("INSERT INTO oauth_codes VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (_hash(code), pending["client_id"], redirect_uri, pending["scope"], pending["resource"],
                    pending["code_challenge"], int(time.time()) + CODE_TTL))
    params["code"] = code
    return RedirectResponse(redirect_uri + ("&" if "?" in redirect_uri else "?") + urlencode(params), status_code=302)


@router.post("/oauth2/token")
async def token(request: Request):
    form = _form(await request.body())
    grant = form.get("grant_type", "")
    client_id = form.get("client_id", "")
    if not client_id:
        return _oauth_error("invalid_client", "client_id is required.")
    try:
        _client(client_id)
    except HTTPException:
        return _oauth_error("invalid_client", "Unknown OAuth client.")
    if grant == "authorization_code":
        code = form.get("code", "")
        redirect_uri = form.get("redirect_uri", "")
        verifier = form.get("code_verifier", "")
        resource = form.get("resource", "")
        if not 43 <= len(verifier) <= 128 or resource != _origin():
            return _oauth_error("invalid_grant", "Invalid PKCE verifier or resource.")
        expected = _b64(hashlib.sha256(verifier.encode("ascii")).digest())
        with closing(_connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM oauth_codes WHERE code_hash = ?", (_hash(code),)).fetchone()
            if row is None or row["client_id"] != client_id or row["redirect_uri"] != redirect_uri or row["resource"] != resource or int(row["expires_at"]) < int(time.time()) or not hmac.compare_digest(row["code_challenge"], expected):
                db.rollback()
                return _oauth_error("invalid_grant", "Authorization code, redirect URI or PKCE verification failed.")
            db.execute("DELETE FROM oauth_codes WHERE code_hash = ?", (_hash(code),))
            refresh = _new_refresh(db, client_id, row["scope"], resource)
            db.commit()
        access = _issue_access(client_id, row["scope"], resource)
        return JSONResponse({"access_token": access, "token_type": "Bearer", "expires_in": ACCESS_TTL,
                             "refresh_token": refresh, "scope": row["scope"]},
                            headers={"Cache-Control": "no-store", "Pragma": "no-cache"})
    if grant == "refresh_token":
        refresh = form.get("refresh_token", "")
        resource = form.get("resource", "")
        with closing(_connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM oauth_refresh_tokens WHERE token_hash = ?", (_hash(refresh),)).fetchone()
            if row is None or row["client_id"] != client_id or row["resource"] != resource or resource != _origin() or int(row["expires_at"]) < int(time.time()):
                db.rollback()
                return _oauth_error("invalid_grant", "Refresh token is invalid, expired or already rotated.")
            db.execute("DELETE FROM oauth_refresh_tokens WHERE token_hash = ?", (_hash(refresh),))
            replacement = _new_refresh(db, client_id, row["scope"], row["resource"], row["family_id"])
            db.commit()
        access = _issue_access(client_id, row["scope"], row["resource"])
        return JSONResponse({"access_token": access, "token_type": "Bearer", "expires_in": ACCESS_TTL,
                             "refresh_token": replacement, "scope": row["scope"]},
                            headers={"Cache-Control": "no-store", "Pragma": "no-cache"})
    return _oauth_error("unsupported_grant_type", "Only authorization_code and refresh_token are supported.")


@router.post("/oauth2/revoke")
async def revoke(request: Request):
    form = _form(await request.body())
    token_value = form.get("token", "")
    if token_value:
        with closing(_connect()) as db:
            db.execute("DELETE FROM oauth_refresh_tokens WHERE token_hash = ?", (_hash(token_value),))
    return Response(status_code=200)


@router.get("/oauth2/health")
async def oauth_health():
    return {"oauth_ready": is_ready(), "persistent_state_confirmed": is_ready(),
            "client_registration": "dynamic", "grant_types": ["authorization_code", "refresh_token"],
            "pkce": "S256", "scopes": [SCOPE, OFFLINE_SCOPE]}
