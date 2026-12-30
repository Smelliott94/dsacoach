import hashlib
import json
import os
import tempfile
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import httpx2
from fastapi import HTTPException
from filelock import FileLock

from backend.ai import transport
from backend.ai.models import AUTO_MODEL
from backend.auth import oauth

FILE = Path.home() / ".config" / "dsacoach" / "chatgpt.json"
EXPIRY_LEEWAY = 60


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
    for key in ("host", "active", "model"):
        if isinstance(raw.get(key), str) and raw[key]:
            data[key] = raw[key]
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


def _account_key(sub: str, client_id: str) -> str:
    digest = hashlib.sha256(f"{oauth.ISSUER}|{client_id}|{sub}".encode()).hexdigest()[
        :16
    ]
    return f"acct_{digest}"


def _has_tokens(account: dict[str, Any]) -> bool:
    tokens = account.get("tokens")
    return isinstance(tokens, dict) and bool(tokens.get("access"))


def plan_enabled(account: dict[str, Any]) -> bool:
    tokens = account.get("tokens")
    if not isinstance(tokens, dict):
        return False
    scope = tokens.get("scope")
    if not scope:
        # Tokens populated directly without scope metadata default to enabled.
        return True
    return oauth.PLAN_SCOPE in scope.split()


def public_status(data: dict[str, Any]) -> dict[str, Any]:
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
                "planEnabled": connected and plan_enabled(info),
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
    doc = oauth.discover()
    try:
        response = transport.http.post(
            doc["token_endpoint"],
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": client_id,
                "resource": transport.API_BASE,
            },
            headers={"Accept": "application/json"},
        )
    except httpx2.TimeoutException as exc:
        raise HTTPException(
            504, "Token refresh timed out. Check your connection and retry."
        ) from exc
    except httpx2.HTTPError as exc:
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
    update_tokens(tokens, body, access)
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
        if not plan_enabled(account):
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


def _next_active(accounts: dict[str, Any]) -> str | None:
    return next(
        (
            aid
            for aid, info in accounts.items()
            if isinstance(info, dict) and _has_tokens(info)
        ),
        None,
    )


def update_tokens(tokens: dict, body: dict, access: str) -> None:
    """Keep the existing refresh token when the provider does not rotate it."""
    tokens["access"] = access
    if isinstance(body.get("refresh_token"), str) and body["refresh_token"]:
        tokens["refresh"] = body["refresh_token"]
    if isinstance(body.get("scope"), str):
        tokens["scope"] = body["scope"]
    expires_in = body.get("expires_in")
    if isinstance(expires_in, (int, float)):
        tokens["expires"] = int(time.time()) + int(expires_in)


def connect(claims: dict, token_data: dict, issued_client_id: str, target: str | None):
    sub = claims["sub"]
    email = claims.get("email") if isinstance(claims.get("email"), str) else None
    name = claims.get("name") if isinstance(claims.get("name"), str) else None
    label = email or name or "ChatGPT account"
    tokens = {}
    update_tokens(tokens, token_data, token_data["access_token"])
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

        if target in matches:
            account_id = target
        elif target in accounts and not accounts[target].get("sub"):
            account_id = target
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
    return label


def disconnect(target: str | None, *, remove: bool):
    with profiles() as data:
        accounts = data["accounts"]
        target = target or data.get("active")
        account = accounts.get(target)
        if not isinstance(account, dict):
            if remove:
                raise HTTPException(404, "Account not found.")
            return {**public_status(data), "revoked": False}
        tokens = account.pop("tokens", None)
        if remove:
            del accounts[target]
        if data.get("active") == target:
            data["active"] = _next_active(accounts)
        save(data)
        status = public_status(data)
    refresh = tokens.get("refresh") if isinstance(tokens, dict) else None
    return {**status, "revoked": oauth.revoke_token(refresh, account.get("clientId"))}
