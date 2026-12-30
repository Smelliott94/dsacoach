import base64
import hashlib
import secrets
import time
from typing import Any

import httpx2
import jwt
from fastapi import HTTPException
from jwt import PyJWK

from backend.ai import transport

ISSUER = "https://auth.openai.com"
DISCOVERY_URL = f"{ISSUER}/.well-known/openid-configuration"
REDIRECT_URI = "http://127.0.0.1:8765/auth/callback"
AGENT_NAME = "DSA Coach"
DYNAMIC_CLIENT_ID = "dynamic_agent_client"
SCOPES = "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct"
PLAN_SCOPE = "chatgpt.tokens.use.direct"
_discovery_cache: tuple[float, dict[str, Any]] | None = None
_jwks_cache: tuple[float, dict[str, Any]] | None = None


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def pkce_pair() -> tuple[str, str]:
    verifier = b64url(secrets.token_bytes(32))
    challenge = b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


def discover() -> dict[str, Any]:
    global _discovery_cache
    now = time.time()
    if _discovery_cache and now - _discovery_cache[0] < 3600:
        return _discovery_cache[1]
    try:
        response = transport.http.get(DISCOVERY_URL)
        response.raise_for_status()
        doc = response.json()
    except (httpx2.HTTPError, ValueError) as exc:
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
        response = transport.http.get(jwks_uri)
        response.raise_for_status()
        data = response.json()
    except (httpx2.HTTPError, ValueError) as exc:
        raise HTTPException(
            503, "Could not fetch OpenAI signing keys. Please retry."
        ) from exc
    if not isinstance(data.get("keys"), list):
        raise HTTPException(502, "Invalid OpenAI signing key set.")
    _jwks_cache = (now, data)
    return data


def verify_id_token(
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


def revoke_token(refresh_token: str | None, client_id: str | None) -> bool:
    if not refresh_token or not client_id:
        return False
    try:
        doc = discover()
        endpoint = doc.get("revocation_endpoint")
        if isinstance(endpoint, str) and endpoint.startswith("https://"):
            response = transport.http.post(
                endpoint,
                data={
                    "token": refresh_token,
                    "token_type_hint": "refresh_token",
                    "client_id": client_id,
                },
            )
            return response.is_success
    except (HTTPException, httpx2.HTTPError):
        return False
    return False
