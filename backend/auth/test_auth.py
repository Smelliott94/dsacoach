import json
import os
import time
from urllib.parse import parse_qs, urlsplit

import httpx2
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.testclient import TestClient
from jwt.algorithms import RSAAlgorithm

from backend import app
from backend.ai import transport
from backend.auth import accounts, routes
from backend.auth import oauth as protocol

DISCOVERY = {
    "issuer": protocol.ISSUER,
    "authorization_endpoint": f"{protocol.ISSUER}/api/accounts/authorize",
    "token_endpoint": f"{protocol.ISSUER}/api/accounts/oauth/token",
    "jwks_uri": f"{protocol.ISSUER}/.well-known/jwks.json",
    "revocation_endpoint": f"{protocol.ISSUER}/api/accounts/oauth/revoke",
}


@pytest.fixture
def oauth(monkeypatch, tmp_path):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = json.loads(RSAAlgorithm.to_jwk(private_key.public_key()))
    jwk.update(kid="test-key", use="sig", alg="RS256")

    monkeypatch.setattr(accounts, "FILE", tmp_path / "chatgpt.json")
    monkeypatch.setattr(protocol, "_discovery_cache", None)
    monkeypatch.setattr(protocol, "_jwks_cache", None)
    routes._pending.clear()

    state = {
        "sub": "user-123",
        "email": "learner@example.com",
        "scope": protocol.SCOPES,
        "client_id": "oaiapp_test123",
        "access": "access-1",
        "refresh": "refresh-1",
        "nonce": None,
        "revoke_status": 200,
        "refresh_status": 200,
        "calls": [],
    }

    def sign_id_token(client_id, nonce, sub=None, email=None):
        now = int(time.time())
        claims = {
            "iss": protocol.ISSUER,
            "aud": client_id,
            "sub": sub or state["sub"],
            "email": email or state["email"],
            "nonce": nonce,
            "iat": now,
            "exp": now + 600,
        }
        return jwt.encode(
            claims, private_key, algorithm="RS256", headers={"kid": "test-key"}
        )

    def fake(request):
        state["calls"].append(request)
        if str(request.url) == protocol.DISCOVERY_URL:
            return httpx2.Response(200, json=DISCOVERY)
        if str(request.url) == DISCOVERY["jwks_uri"]:
            return httpx2.Response(200, json={"keys": [jwk]})
        if str(request.url) == DISCOVERY["token_endpoint"]:
            form = parse_qs(request.content.decode())
            if form.get("grant_type") == ["refresh_token"]:
                if state["refresh_status"] != 200:
                    return httpx2.Response(
                        state["refresh_status"], json={"error": "invalid_grant"}
                    )
                return httpx2.Response(
                    200,
                    json={
                        "access_token": "access-refreshed",
                        "refresh_token": "refresh-refreshed",
                        "expires_in": 3600,
                        "scope": state["scope"],
                    },
                )
            nonce = state["nonce"]
            id_token = sign_id_token(form["client_id"][0], nonce)
            return httpx2.Response(
                200,
                json={
                    "access_token": state["access"],
                    "refresh_token": state["refresh"],
                    "id_token": id_token,
                    "expires_in": 3600,
                    "scope": state["scope"],
                },
            )
        if str(request.url) == DISCOVERY["revocation_endpoint"]:
            return httpx2.Response(state["revoke_status"])
        if request.url.path == "/v1/models":
            assert request.headers["authorization"] == f"Bearer {state['access']}"
            return httpx2.Response(
                200,
                json={
                    "models": [
                        {
                            "slug": "hidden-model",
                            "display_name": "Hidden",
                            "visibility": "hide",
                        },
                        {
                            "slug": "first-visible",
                            "display_name": "First Visible",
                            "visibility": "list",
                        },
                        {
                            "slug": "second-visible",
                            "display_name": "Second Visible",
                            "visibility": "list",
                        },
                    ]
                },
            )
        raise AssertionError(f"Unexpected request: {request.method} {request.url}")

    monkeypatch.setattr(
        transport, "http", httpx2.Client(transport=httpx2.MockTransport(fake))
    )
    return TestClient(app.app), state


def _complete_login(client, state, account=None, prompt_consent=False):
    started = client.post(
        "/api/auth/start",
        json={"account": account, "prompt_consent": prompt_consent},
    )
    assert started.status_code == 200
    assert started.headers["cache-control"] == "no-store"
    assert started.headers["referrer-policy"] == "no-referrer"
    query = parse_qs(urlsplit(started.json()["url"]).query)
    state["nonce"] = query["nonce"][0]
    callback = client.get(
        "/auth/callback",
        params={
            "code": "auth-code",
            "state": query["state"][0],
            "client_id": state["client_id"],
        },
    )
    return query, callback


def test_dynamic_registration_callback_and_signout(oauth):
    client, state = oauth
    query, callback = _complete_login(client, state)
    assert query["client_id"] == [protocol.DYNAMIC_CLIENT_ID]
    assert query["agent_name_hint"] == [protocol.AGENT_NAME]
    assert query["code_challenge_method"] == ["S256"]
    assert query["resource"] == [transport.API_BASE]
    assert query["ext_agent_host_id"][0].startswith("urn:uuid:")
    assert callback.status_code == 200
    assert callback.headers["cache-control"] == "no-store"
    assert callback.headers["referrer-policy"] == "no-referrer"
    assert "learner@example.com" in callback.text

    if os.name != "nt":
        assert (accounts.FILE.stat().st_mode & 0o777) == 0o600

    status = client.get("/api/assessment/status")
    assert status.status_code == 200
    assert status.headers["cache-control"] == "no-store"
    body = status.json()
    assert body["active"]
    assert body["accounts"][0]["email"] == "learner@example.com"
    assert body["accounts"][0]["connected"] is True
    assert body["accounts"][0]["planEnabled"] is True
    account_id = body["active"]
    host = query["ext_agent_host_id"][0]

    # Models endpoint filters to visibility == "list" in server order.
    models = client.get("/api/auth/models")
    assert models.status_code == 200
    assert models.json()["models"] == [
        {"slug": "first-visible", "display_name": "First Visible"},
        {"slug": "second-visible", "display_name": "Second Visible"},
    ]

    # Model preference persists.
    updated = client.post("/api/auth/model", json={"model": "second-visible"})
    assert updated.json()["model"] == "second-visible"

    # Sign-out revokes refresh token, clears tokens, keeps registration and label.
    signed_out = client.post("/api/auth/signout", json={"account": account_id})
    assert signed_out.status_code == 200
    assert signed_out.json()["active"] is None
    assert signed_out.json()["revoked"] is True
    assert signed_out.json()["accounts"][0]["label"] == "learner@example.com"
    assert signed_out.json()["accounts"][0]["connected"] is False

    # Reconnect reuses the saved client_id and stable host ID.
    reconnect_query, reconnect_cb = _complete_login(client, state, account=account_id)
    assert reconnect_cb.status_code == 200
    assert reconnect_query["client_id"] == [state["client_id"]]
    assert "agent_name_hint" not in reconnect_query
    assert reconnect_query["ext_agent_host_id"] == [host]


def test_callback_rejects_bad_state_and_nonce(oauth):
    client, state = oauth
    bad_state = client.get("/auth/callback", params={"code": "x", "state": "invalid"})
    assert bad_state.status_code == 400
    assert "expired" in bad_state.text.lower()

    started = client.post("/api/auth/start", json={})
    query = parse_qs(urlsplit(started.json()["url"]).query)
    state["nonce"] = "wrong-nonce"
    bad_nonce = client.get(
        "/auth/callback",
        params={
            "code": "auth-code",
            "state": query["state"][0],
            "client_id": state["client_id"],
        },
    )
    assert bad_nonce.status_code == 400
    assert "nonce" in bad_nonce.text.lower()
    assert client.get("/api/assessment/status").json()["active"] is None


def test_missing_plan_scope_blocks_inference(oauth):
    client, state = oauth
    state["scope"] = "openid profile email offline_access"
    _, callback = _complete_login(client, state)
    assert callback.status_code == 200
    assert "without plan usage" in callback.text.lower()
    status = client.get("/api/assessment/status").json()
    assert status["accounts"][0]["connected"] is True
    assert status["accounts"][0]["planEnabled"] is False
    assert client.get("/api/auth/models").status_code == 403


def test_account_switching_and_refresh(oauth):
    client, state = oauth
    _, _ = _complete_login(client, state)
    first_id = client.get("/api/assessment/status").json()["active"]

    state.update(
        sub="user-456",
        email="second@example.com",
        client_id="oaiapp_second456",
        access="access-2",
    )
    _, _ = _complete_login(client, state)
    status = client.get("/api/assessment/status").json()
    second_id = status["active"]
    assert second_id != first_id
    assert len(status["accounts"]) == 2

    switched = client.post("/api/auth/account", json={"account": first_id}).json()
    assert switched["active"] == first_id

    # Expired token triggers refresh automatically.
    with accounts.profiles() as data:
        data["accounts"][first_id]["tokens"]["expires"] = 1
        accounts.save(data)
    token, _ = accounts.get_access_token()
    assert token == "access-refreshed"

    # Rejected refresh clears tokens and returns 401.
    state["refresh_status"] = 400
    with pytest.raises(HTTPException) as exc:
        accounts.get_access_token(force_refresh=True)
    assert exc.value.status_code == 401
    assert client.get("/api/assessment/status").json()["active"] is None


def test_revocation_failure_still_clears_local_tokens(oauth):
    client, state = oauth
    state["revoke_status"] = 500
    _complete_login(client, state)
    result = client.post("/api/auth/signout", json={}).json()
    assert result["active"] is None
    assert result["revoked"] is False


def test_csrf_guard_blocks_cross_site_start(oauth):
    client, _ = oauth
    response = client.post(
        "/api/auth/start",
        json={},
        headers={"sec-fetch-site": "cross-site"},
    )
    assert response.status_code == 403


def test_same_sub_new_client_id_deduplicates_and_merges_legacy(oauth):
    client, state = oauth
    # Seed a legacy disconnected entry with matching sub and a second entry
    # with the same email but missing sub.
    with accounts.profiles() as data:
        data["accounts"]["oaiapp_legacy"] = {
            "label": "learner@example.com · 1",
            "email": None,
            "clientId": None,
            "sub": state["sub"],
        }
        data["accounts"]["acct_no_sub"] = {
            "label": "learner@example.com",
            "email": "learner@example.com",
            "clientId": "oaiapp_old",
            "tokens": {"access": "old-access", "scope": protocol.SCOPES},
        }
        data["active"] = "acct_no_sub"
        accounts.save(data)

    initial_rev = client.get("/api/assessment/status").json()["revision"]
    state["client_id"] = "oaiapp_new999"
    _, cb = _complete_login(client, state)
    assert cb.status_code == 200

    status = client.get("/api/assessment/status").json()
    assert status["revision"] == initial_rev + 1
    assert len(status["accounts"]) == 1
    assert status["active"] == "acct_no_sub"
    assert status["accounts"][0]["connected"] is True

    # Removing the account clears it from storage.
    removed = client.post("/api/auth/remove", json={"account": status["active"]})
    assert removed.status_code == 200
    assert removed.json()["active"] is None
    assert removed.json()["accounts"] == []
    assert (
        client.post("/api/auth/remove", json={"account": "missing"}).status_code == 404
    )


def test_same_sub_without_target_account_reuses_single_entry(oauth):
    client, state = oauth
    _complete_login(client, state)
    first = client.get("/api/assessment/status").json()
    assert len(first["accounts"]) == 1

    state["client_id"] = "oaiapp_another_client"
    _complete_login(client, state)
    second = client.get("/api/assessment/status").json()
    assert len(second["accounts"]) == 1
    assert second["active"] == first["active"]
    assert second["revision"] == first["revision"] + 1


def test_cancelled_callback_escapes_provider_message(oauth):
    client, _ = oauth
    response = client.get(
        "/auth/callback",
        params={"error": "cancelled", "error_description": "<b>cancelled</b>"},
    )
    assert response.status_code == 400
    assert "&lt;b&gt;cancelled&lt;/b&gt;" in response.text
    assert "<b>cancelled</b>" not in response.text
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"


def test_sign_out_without_active_account_is_idempotent(oauth):
    client, _ = oauth
    response = client.post("/api/auth/signout", json={})
    assert response.is_success
    assert response.json()["active"] is None
    assert response.json()["revoked"] is False
