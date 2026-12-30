import html
import secrets
import threading
import time
from pathlib import Path
from string import Template
from typing import Annotated, Any
from urllib.parse import urlencode

import httpx2
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field

from backend.ai import transport
from backend.ai.models import fetch_models
from backend.auth import accounts, oauth

PENDING_TTL = 600
router = APIRouter()
_lock = threading.Lock()
_pending: dict[str, dict[str, Any]] = {}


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


def _prune_pending() -> None:
    now = time.time()
    expired = [k for k, v in _pending.items() if now - v["created"] > PENDING_TTL]
    for key in expired:
        _pending.pop(key, None)


_CALLBACK = Template(
    Path(__file__).with_name("callback.html").read_text(encoding="utf-8")
)


def _callback_html(title: str, message: str, ok: bool) -> HTMLResponse:
    body = _CALLBACK.substitute(
        color="#21644f" if ok else "#8b2d2d",
        safe_title=html.escape(title),
        safe_message=html.escape(message),
    )
    return HTMLResponse(
        content=body,
        status_code=200 if ok else 400,
        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
    )


@router.get("/api/assessment/status")
def assessment_status():
    with accounts.profiles() as data:
        return accounts.public_status(data)


@router.get("/api/auth/models")
def list_models():
    token, _ = accounts.get_access_token()
    try:
        models = fetch_models(token)
    except HTTPException as exc:
        if exc.status_code != 401:
            raise
        token, _ = accounts.get_access_token(force_refresh=True)
        models = fetch_models(token)
    return {"models": models}


@router.post("/api/auth/start")
def start_auth(request: StartRequest | None = None):
    body = request or StartRequest()
    doc = oauth.discover()
    with accounts.profiles() as data:
        host = data["host"]
        account = data["accounts"].get(body.account) if body.account else None
        existing_client = account.get("clientId") if isinstance(account, dict) else None
        # Ensure host ID is persisted before initiating sign-in.
        if not accounts.FILE.exists():
            accounts.save(data)
    client_id = existing_client or oauth.DYNAMIC_CLIENT_ID
    verifier, challenge = oauth.pkce_pair()
    state = oauth.b64url(secrets.token_bytes(24))
    nonce = oauth.b64url(secrets.token_bytes(24))
    params: dict[str, str] = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": oauth.REDIRECT_URI,
        "scope": oauth.SCOPES,
        "resource": transport.API_BASE,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": state,
        "nonce": nonce,
        "ext_agent_host_id": host,
    }
    if client_id == oauth.DYNAMIC_CLIENT_ID:
        params["agent_name_hint"] = oauth.AGENT_NAME
    if body.prompt_consent or (account and not accounts.plan_enabled(account)):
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
    code: str | None = None,
    state: str | None = None,
    client_id: str | None = None,
    error: str | None = None,
    error_description: str | None = None,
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
        doc = oauth.discover()
        response = transport.http.post(
            doc["token_endpoint"],
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": oauth.REDIRECT_URI,
                "client_id": issued_client_id,
                "code_verifier": pending["verifier"],
                "resource": transport.API_BASE,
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
        claims = oauth.verify_id_token(
            id_token, issued_client_id, pending["nonce"], doc["jwks_uri"]
        )
    except HTTPException as exc:
        return _callback_html("Sign-in failed", str(exc.detail), ok=False)
    except (httpx2.HTTPError, ValueError):
        return _callback_html(
            "Sign-in failed",
            "Could not reach OpenAI to finish signing in. Check your connection and retry.",
            ok=False,
        )

    label = accounts.connect(
        claims, token_data, issued_client_id, pending.get("target_account")
    )
    scope = token_data.get("scope")
    if not isinstance(scope, str) or oauth.PLAN_SCOPE not in scope.split():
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
    with accounts.profiles() as data:
        if item.account not in data["accounts"]:
            raise HTTPException(404, "Account not found.")
        data["active"] = item.account
        accounts.save(data)
        return accounts.public_status(data)


@router.post("/api/auth/model")
def set_model(item: ModelSelection):
    with accounts.profiles() as data:
        data["model"] = item.model
        accounts.save(data)
        return accounts.public_status(data)


@router.post("/api/auth/signout")
def sign_out(item: SignOutRequest | None = None):
    return accounts.disconnect(item.account if item else None, remove=False)


@router.post("/api/auth/remove")
def remove_account(item: AccountSelection):
    return accounts.disconnect(item.account, remove=True)
