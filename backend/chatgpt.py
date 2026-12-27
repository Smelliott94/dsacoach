"""Sign in with ChatGPT (SIWC) OAuth account storage and token management."""

import base64
import hashlib
import html
import json
import os
import secrets
import tempfile
import threading
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Annotated, Any
from urllib.parse import urlencode

import httpx
import jwt
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from filelock import FileLock
from jwt import PyJWK
from pydantic import BaseModel, ConfigDict, Field

FILE = Path.home() / ".config" / "dsacoach" / "chatgpt.json"
ISSUER = "https://auth.openai.com"
DISCOVERY_URL = f"{ISSUER}/.well-known/openid-configuration"
API_BASE = "https://api.openai.com/v1"
REDIRECT_URI = "http://127.0.0.1:8765/auth/callback"
AGENT_NAME = "DSA Coach"
DYNAMIC_CLIENT_ID = "dynamic_agent_client"
SCOPES = "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct"
PLAN_SCOPE = "chatgpt.tokens.use.direct"
PENDING_TTL = 600
EXPIRY_LEEWAY = 60
AUTO_MODEL = "auto"

router = APIRouter()
http = httpx.Client(timeout=httpx.Timeout(60.0, connect=10.0))

_lock = threading.Lock()
_pending: dict[str, dict[str, Any]] = {}
_discovery_cache: tuple[float, dict[str, Any]] | None = None
_jwks_cache: tuple[float, dict[str, Any]] | None = None


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class StartRequest(Strict):
    account: str | None = Field(default=None, max_length=256)
    prompt_consent: bool = False


class AccountSelection(Strict):
    account: str = Field(min_length=1, max_length=256)


class ModelSelection(Strict):
    model: Annotated[str, Field(min_length=1, max_length=128)]


class SignOutRequest(Strict):
    account: str | None = Field(default=None, max_length=256)


def _default_data() -> dict[str, Any]:
    return {
        "host": f"urn:uuid:{uuid.uuid4()}",
        "active": None,
        "model": AUTO_MODEL,
        "revision": 0,
        "accounts": {},
    }


def _ensure_dir() -> Path:
    parent = FILE.parent
    parent.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        try:
            os.chmod(parent, 0o700)
        except OSError:
            pass
    return parent


def _read_data() -> dict[str, Any]:
    if not FILE.exists():
        return _default_data()
    try:
        raw = json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return _default_data()
    if not isinstance(raw, dict):
        return _default_data()
    data = _default_data()
    if isinstance(raw.get("host"), str) and raw["host"]:
        data["host"] = raw["host"]
    if isinstance(raw.get("active"), str) and raw["active"]:
        data["active"] = raw["active"]
    if isinstance(raw.get("model"), str) and raw["model"]:
        data["model"] = raw["model"]
    if isinstance(raw.get("revision"), int) and raw["revision"] >= 0:
        data["revision"] = raw["revision"]
    if isinstance(raw.get("accounts"), dict):
        data["accounts"] = raw["accounts"]
    return data


def save(data: dict[str, Any]) -> None:
    """Persist account registrations and tokens atomically with private permissions."""
    parent = _ensure_dir()
    payload = json.dumps(data, indent=2)
    fd, tmp_name = tempfile.mkstemp(dir=parent, prefix=".chatgpt.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        if os.name != "nt":
            try:
                os.fchmod(fd, 0o600)
            except OSError:
                pass
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, FILE)
        if os.name != "nt":
            try:
                os.chmod(FILE, 0o600)
            except OSError:
                pass
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


@contextmanager
def profiles():
    """Lock and load the local ChatGPT profile store."""
    parent = _ensure_dir()
    lock_path = parent / f".{FILE.name}.lock"
    with FileLock(str(lock_path), timeout=10):
        yield _read_data()


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _pkce_pair() -> tuple[str, str]:
    verifier = _b64url(secrets.token_bytes(32))
    challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


def _discover() -> dict[str, Any]:
    global _discovery_cache
    now = time.time()
    if _discovery_cache and now - _discovery_cache[0] < 3600:
        return _discovery_cache[1]
    try:
        response = http.get(DISCOVERY_URL)
        response.raise_for_status()
        doc = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(
            503,
            "Could not reach OpenAI sign-in metadata. Check your internet connection.",
        ) from exc
    if doc.get("issuer") != ISSUER:
        raise HTTPException(502, "Unexpected OpenAI sign-in issuer.")
    for key in ("authorization_endpoint", "token_endpoint", "jwks_uri"):
        if not isinstance(doc.get(key), str) or not doc[key].startswith("https://"):
            raise HTTPException(502, f"Missing OpenAI OAuth endpoint: {key}.")
    _discovery_cache = (now, doc)
    return doc


def _jwks(jwks_uri: str, force: bool = False) -> dict[str, Any]:
    global _jwks_cache
    now = time.time()
    if not force and _jwks_cache and now - _jwks_cache[0] < 3600:
        return _jwks_cache[1]
    try:
        response = http.get(jwks_uri)
        response.raise_for_status()
        data = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(
            503, "Could not fetch OpenAI signing keys. Please retry."
        ) from exc
    if not isinstance(data.get("keys"), list):
        raise HTTPException(502, "Invalid OpenAI signing key set.")
    _jwks_cache = (now, data)
    return data


def _verify_id_token(
    id_token: str, client_id: str, nonce: str, jwks_uri: str
) -> dict[str, Any]:
    try:
        header = jwt.get_unverified_header(id_token)
    except jwt.InvalidTokenError as exc:
        raise HTTPException(502, "Invalid ID token header.") from exc
    kid = header.get("kid")
    alg = header.get("alg")
    if not isinstance(alg, str) or alg not in (
        "RS256",
        "RS384",
        "RS512",
        "ES256",
        "ES384",
    ):
        raise HTTPException(502, "Unsupported ID token signing algorithm.")
    key_data = None
    for refresh in (False, True):
        keys = _jwks(jwks_uri, force=refresh)["keys"]
        key_data = next(
            (k for k in keys if not kid or k.get("kid") == kid),
            None,
        )
        if key_data:
            break
    if not key_data:
        raise HTTPException(502, "Could not match ID token signing key.")
    try:
        public_key = PyJWK.from_dict(key_data).key
        claims = jwt.decode(
            id_token,
            key=public_key,
            algorithms=[alg],
            audience=client_id,
            issuer=ISSUER,
            options={"require": ["sub", "iss", "aud", "exp", "iat"]},
        )
    except jwt.InvalidTokenError as exc:
        raise HTTPException(502, "ID token verification failed.") from exc
    if claims.get("nonce") != nonce:
        raise HTTPException(502, "ID token nonce mismatch.")
    return claims


def _account_key(sub: str, client_id: str) -> str:
    digest = hashlib.sha256(f"{ISSUER}|{client_id}|{sub}".encode()).hexdigest()[:16]
    return f"acct_{digest}"


def _has_tokens(account: dict[str, Any]) -> bool:
    tokens = account.get("tokens")
    return isinstance(tokens, dict) and bool(tokens.get("access"))


def _plan_enabled(account: dict[str, Any]) -> bool:
    tokens = account.get("tokens")
    if not isinstance(tokens, dict):
        return False
    scope = tokens.get("scope")
    if not scope:
        # Tokens populated directly without scope metadata default to enabled.
        return True
    return PLAN_SCOPE in scope.split()


def _public_status(data: dict[str, Any]) -> dict[str, Any]:
    accounts = []
    for account_id, info in data["accounts"].items():
        if not isinstance(info, dict):
            continue
        connected = _has_tokens(info)
        accounts.append(
            {
                "id": account_id,
                "label": info.get("label") or info.get("email") or "ChatGPT account",
                "email": info.get("email"),
                "connected": connected,
                "planEnabled": connected and _plan_enabled(info),
            }
        )
    active = data.get("active")
    if active not in data["accounts"]:
        active = None
    active_info = data["accounts"].get(active) if active else None
    return {
        "active": active
        if isinstance(active_info, dict) and _has_tokens(active_info)
        else None,
        "selected": active,
        "model": data.get("model") or AUTO_MODEL,
        "revision": int(data.get("revision", 0)),
        "accounts": accounts,
    }


def _prune_pending() -> None:
    now = time.time()
    expired = [k for k, v in _pending.items() if now - v["created"] > PENDING_TTL]
    for key in expired:
        _pending.pop(key, None)


def _refresh_account(data: dict[str, Any], account_id: str) -> dict[str, Any] | None:
    account = data["accounts"].get(account_id)
    if not isinstance(account, dict):
        return None
    tokens = account.get("tokens")
    if not isinstance(tokens, dict):
        return None
    refresh_token = tokens.get("refresh")
    client_id = account.get("clientId")
    if not refresh_token or not client_id:
        return None
    doc = _discover()
    try:
        response = http.post(
            doc["token_endpoint"],
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": client_id,
                "resource": API_BASE,
            },
            headers={"Accept": "application/json"},
        )
    except httpx.TimeoutException as exc:
        raise HTTPException(
            504, "Token refresh timed out. Check your connection and retry."
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            503, "Could not refresh your ChatGPT session. Check your connection."
        ) from exc
    if response.status_code in (400, 401):
        account.pop("tokens", None)
        save(data)
        raise HTTPException(
            401, "Your ChatGPT session expired. Reconnect from the top right menu."
        )
    if not response.is_success:
        raise HTTPException(
            503, "Could not refresh your ChatGPT session. Please retry."
        )
    try:
        body = response.json()
    except ValueError as exc:
        raise HTTPException(502, "Invalid token refresh response.") from exc
    access = body.get("access_token")
    if not isinstance(access, str) or not access:
        raise HTTPException(502, "Missing access token in refresh response.")
    expires_in = body.get("expires_in")
    tokens["access"] = access
    if isinstance(body.get("refresh_token"), str) and body["refresh_token"]:
        tokens["refresh"] = body["refresh_token"]
    if isinstance(body.get("scope"), str):
        tokens["scope"] = body["scope"]
    if isinstance(expires_in, (int, float)):
        tokens["expires"] = int(time.time()) + int(expires_in)
    account["tokens"] = tokens
    save(data)
    return tokens


def get_access_token(force_refresh: bool = False) -> tuple[str, str]:
    """Return (access_token, preferred_model) for the active ChatGPT account."""
    with profiles() as data:
        active = data.get("active")
        account = data["accounts"].get(active) if active else None
        if not active or not isinstance(account, dict) or not _has_tokens(account):
            raise HTTPException(
                401,
                "Connect an eligible ChatGPT Plus or Pro account in the top right to use GPT features.",
            )
        if not _plan_enabled(account):
            raise HTTPException(
                403,
                "ChatGPT plan usage is not enabled for this account. Reconnect and approve plan usage.",
            )
        tokens = account["tokens"]
        expires = tokens.get("expires")
        expired = (
            isinstance(expires, (int, float)) and expires <= time.time() + EXPIRY_LEEWAY
        )
        if force_refresh or expired:
            refreshed = _refresh_account(data, active)
            if refreshed is None:
                if expired:
                    raise HTTPException(
                        401,
                        "Your ChatGPT session expired. Reconnect from the top right menu.",
                    )
            else:
                tokens = refreshed
        return tokens["access"], data.get("model") or AUTO_MODEL


def fetch_models(access_token: str) -> list[dict[str, str]]:
    """Fetch visible models for the signed-in account in server order."""
    try:
        response = http.get(
            f"{API_BASE}/models",
            headers={"Authorization": f"Bearer {access_token}"},
        )
    except httpx.TimeoutException as exc:
        raise HTTPException(
            504, "Loading models timed out. Check your connection and retry."
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            503, "Could not load ChatGPT models. Check your connection."
        ) from exc
    if response.status_code == 401:
        raise HTTPException(
            401, "Your ChatGPT session was rejected. Reconnect from the top right menu."
        )
    if response.status_code == 403:
        raise HTTPException(
            403,
            "This account is not permitted to use ChatGPT plan access here. Check your plan eligibility.",
        )
    if response.status_code == 429:
        raise HTTPException(
            429, "ChatGPT usage limit reached. Continue locally or try again later."
        )
    if not response.is_success:
        raise HTTPException(
            503, "Could not load ChatGPT models. Please try again shortly."
        )
    try:
        payload = response.json()
    except ValueError as exc:
        raise HTTPException(502, "Invalid models response from OpenAI.") from exc
    items = payload.get("models")
    if not isinstance(items, list):
        raise HTTPException(502, "Unexpected models response format from OpenAI.")
    models = []
    for item in items:
        if not isinstance(item, dict) or item.get("visibility") != "list":
            continue
        slug = item.get("slug")
        if not isinstance(slug, str) or not slug:
            continue
        label = item.get("display_name")
        models.append(
            {
                "slug": slug,
                "display_name": label if isinstance(label, str) and label else slug,
            }
        )
    return models


def resolve_model(requested: str, access_token: str) -> str:
    if requested != AUTO_MODEL:
        return requested
    models = fetch_models(access_token)
    if not models:
        raise HTTPException(
            503,
            "No models are currently listed for this ChatGPT account. Check plan eligibility.",
        )
    return models[0]["slug"]


def _callback_html(title: str, message: str, ok: bool) -> HTMLResponse:
    color = "#21644f" if ok else "#8b2d2d"
    bg = "#f6f8f6"
    safe_title = html.escape(title)
    safe_message = html.escape(message)
    body = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{safe_title} · DSA Coach</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: {bg};
      color: #1f2a24;
      display: grid;
      place-items: center;
      min-height: 100vh;
      margin: 0;
      padding: 24px;
    }}
    main {{
      background: #fff;
      border: 1px solid #d9e2dc;
      border-radius: 16px;
      padding: 28px 32px;
      max-width: 440px;
      text-align: center;
      box-shadow: 0 8px 28px rgba(17, 36, 26, 0.06);
    }}
    h1 {{ font-size: 20px; margin: 0 0 10px; color: {color}; }}
    p {{ font-size: 15px; line-height: 1.5; color: #4a5a52; margin: 0 0 18px; }}
    a {{
      display: inline-block;
      background: #21644f;
      color: #fff;
      text-decoration: none;
      padding: 10px 18px;
      border-radius: 10px;
      font-weight: 600;
      font-size: 14px;
    }}
  </style>
</head>
<body>
  <main>
    <h1>{safe_title}</h1>
    <p>{safe_message}</p>
    <a href="/">Return to DSA Coach</a>
  </main>
</body>
</html>"""
    return HTMLResponse(
        content=body,
        status_code=200 if ok else 400,
        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
    )


@router.get("/api/assessment/status")
def assessment_status():
    with profiles() as data:
        return _public_status(data)


@router.get("/api/auth/models")
def list_models():
    token, _ = get_access_token()
    try:
        models = fetch_models(token)
    except HTTPException as exc:
        if exc.status_code != 401:
            raise
        token, _ = get_access_token(force_refresh=True)
        models = fetch_models(token)
    return {"models": models}


@router.post("/api/auth/start")
def start_auth(request: StartRequest | None = None):
    body = request or StartRequest()
    doc = _discover()
    with profiles() as data:
        host = data["host"]
        account = data["accounts"].get(body.account) if body.account else None
        existing_client = account.get("clientId") if isinstance(account, dict) else None
        # Ensure host ID is persisted before initiating sign-in.
        if not FILE.exists():
            save(data)
    client_id = existing_client or DYNAMIC_CLIENT_ID
    verifier, challenge = _pkce_pair()
    state = _b64url(secrets.token_bytes(24))
    nonce = _b64url(secrets.token_bytes(24))
    params: dict[str, str] = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "resource": API_BASE,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": state,
        "nonce": nonce,
        "ext_agent_host_id": host,
    }
    if client_id == DYNAMIC_CLIENT_ID:
        params["agent_name_hint"] = AGENT_NAME
    if body.prompt_consent or (account and not _plan_enabled(account)):
        params["prompt"] = "consent"
    with _lock:
        _prune_pending()
        _pending[state] = {
            "created": time.time(),
            "verifier": verifier,
            "nonce": nonce,
            "client_id": existing_client,
            "target_account": body.account,
        }
    return {"url": f"{doc['authorization_endpoint']}?{urlencode(params)}"}


@router.get("/auth/callback")
def auth_callback(
    request: Request,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    client_id: str | None = Query(default=None),
    error: str | None = Query(default=None),
    error_description: str | None = Query(default=None),
):
    if error:
        if state:
            with _lock:
                _pending.pop(state, None)
        detail = error_description or error
        return _callback_html(
            "Sign-in cancelled",
            f"ChatGPT sign-in did not complete ({detail}). You can return to DSA Coach and keep studying locally.",
            ok=False,
        )
    if not state or not code:
        return _callback_html(
            "Sign-in incomplete",
            "Missing authorization code or state. Start sign-in again from DSA Coach.",
            ok=False,
        )
    with _lock:
        _prune_pending()
        pending = _pending.pop(state, None)
    if not pending:
        return _callback_html(
            "Sign-in expired",
            "This sign-in link expired or was already used. Start sign-in again from DSA Coach.",
            ok=False,
        )
    issued_client_id = client_id or pending["client_id"]
    if not issued_client_id:
        return _callback_html(
            "Registration missing",
            "OpenAI did not return a client registration ID. Please try connecting again.",
            ok=False,
        )
    try:
        doc = _discover()
        response = http.post(
            doc["token_endpoint"],
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": REDIRECT_URI,
                "client_id": issued_client_id,
                "code_verifier": pending["verifier"],
                "resource": API_BASE,
            },
            headers={"Accept": "application/json"},
        )
        if not response.is_success:
            return _callback_html(
                "Sign-in failed",
                "Could not exchange the authorization code with OpenAI. Please try again from DSA Coach.",
                ok=False,
            )
        token_data = response.json()
        access = token_data.get("access_token")
        id_token = token_data.get("id_token")
        if not isinstance(access, str) or not access or not isinstance(id_token, str):
            return _callback_html(
                "Sign-in incomplete",
                "OpenAI returned an incomplete token response. Please try again.",
                ok=False,
            )
        claims = _verify_id_token(
            id_token, issued_client_id, pending["nonce"], doc["jwks_uri"]
        )
    except HTTPException as exc:
        return _callback_html("Sign-in failed", str(exc.detail), ok=False)
    except (httpx.HTTPError, ValueError):
        return _callback_html(
            "Sign-in failed",
            "Could not reach OpenAI to finish signing in. Check your connection and retry.",
            ok=False,
        )

    sub = claims["sub"]
    email = claims.get("email") if isinstance(claims.get("email"), str) else None
    name = claims.get("name") if isinstance(claims.get("name"), str) else None
    label = email or name or "ChatGPT account"
    scope = token_data.get("scope") if isinstance(token_data.get("scope"), str) else ""
    expires_in = token_data.get("expires_in")
    tokens: dict[str, Any] = {"access": access}
    if isinstance(token_data.get("refresh_token"), str) and token_data["refresh_token"]:
        tokens["refresh"] = token_data["refresh_token"]
    if scope:
        tokens["scope"] = scope
    if isinstance(expires_in, (int, float)):
        tokens["expires"] = int(time.time()) + int(expires_in)

    with profiles() as data:
        accounts = data["accounts"]
        email_key = email.lower() if email else None
        matches = [
            aid
            for aid, info in accounts.items()
            if isinstance(info, dict)
            and (
                info.get("sub") == sub
                or (
                    email_key
                    and not info.get("sub")
                    and isinstance(info.get("email"), str)
                    and info["email"].lower() == email_key
                )
            )
        ]
        target = pending.get("target_account")
        if target in matches:
            account_id = target
        elif target in accounts and not accounts[target].get("sub"):
            account_id = target
            if account_id not in matches:
                matches.append(account_id)
        elif matches:
            account_id = next(
                (aid for aid in matches if _has_tokens(accounts[aid])),
                matches[0],
            )
        else:
            account_id = _account_key(sub, issued_client_id)

        existing = accounts.get(account_id, {})
        if not isinstance(existing, dict):
            existing = {}
        existing.update(
            {
                "sub": sub,
                "label": label,
                "email": email,
                "clientId": issued_client_id,
                "tokens": tokens,
            }
        )
        accounts[account_id] = existing
        for duplicate_id in matches:
            if duplicate_id != account_id:
                accounts.pop(duplicate_id, None)
        data["active"] = account_id
        data["revision"] = int(data.get("revision", 0)) + 1
        save(data)

    if PLAN_SCOPE not in scope.split():
        return _callback_html(
            "Connected without plan usage",
            "Your account signed in, but ChatGPT plan usage was not granted. You can reconnect from DSA Coach to enable GPT features.",
            ok=True,
        )
    return _callback_html(
        "Connected to ChatGPT",
        f"Signed in as {label}. You can close this tab and return to DSA Coach.",
        ok=True,
    )


@router.post("/api/auth/account")
def switch_account(item: AccountSelection):
    with profiles() as data:
        if item.account not in data["accounts"]:
            raise HTTPException(404, "Account not found.")
        data["active"] = item.account
        save(data)
        return _public_status(data)


@router.post("/api/auth/model")
def set_model(item: ModelSelection):
    with profiles() as data:
        data["model"] = item.model
        save(data)
        return _public_status(data)


def _revoke_token(refresh_token: str | None, client_id: str | None) -> bool:
    if not refresh_token or not client_id:
        return False
    try:
        doc = _discover()
        endpoint = doc.get("revocation_endpoint")
        if isinstance(endpoint, str) and endpoint.startswith("https://"):
            response = http.post(
                endpoint,
                data={
                    "token": refresh_token,
                    "token_type_hint": "refresh_token",
                    "client_id": client_id,
                },
            )
            return response.is_success
    except (HTTPException, httpx.HTTPError):
        return False
    return False


def _next_active(accounts: dict[str, Any]) -> str | None:
    return next(
        (
            aid
            for aid, info in accounts.items()
            if isinstance(info, dict) and _has_tokens(info)
        ),
        None,
    )


@router.post("/api/auth/signout")
def sign_out(item: SignOutRequest | None = None):
    body = item or SignOutRequest()
    refresh_token = None
    client_id = None
    with profiles() as data:
        target = body.account or data.get("active")
        account = data["accounts"].get(target) if target else None
        if isinstance(account, dict):
            tokens = account.get("tokens")
            if isinstance(tokens, dict):
                refresh_token = tokens.get("refresh")
            client_id = account.get("clientId")
            account.pop("tokens", None)
            if data.get("active") == target:
                data["active"] = _next_active(data["accounts"])
            save(data)
        status = _public_status(data)
    revoked = _revoke_token(refresh_token, client_id)
    return {**status, "revoked": revoked}


@router.post("/api/auth/remove")
def remove_account(item: AccountSelection):
    refresh_token = None
    client_id = None
    with profiles() as data:
        account = data["accounts"].get(item.account)
        if not isinstance(account, dict):
            raise HTTPException(404, "Account not found.")
        tokens = account.get("tokens")
        if isinstance(tokens, dict):
            refresh_token = tokens.get("refresh")
        client_id = account.get("clientId")
        data["accounts"].pop(item.account, None)
        if data.get("active") == item.account:
            data["active"] = _next_active(data["accounts"])
        save(data)
        status = _public_status(data)
    revoked = _revoke_token(refresh_token, client_id)
    return {**status, "revoked": revoked}
