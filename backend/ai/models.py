import httpx2
from fastapi import HTTPException

from backend.ai import transport

AUTO_MODEL = "auto"


def fetch_models(access_token: str) -> list[dict[str, str]]:
    """Fetch visible models for the signed-in account in server order."""
    try:
        response = transport.http.get(
            f"{transport.API_BASE}/models",
            headers={"Authorization": f"Bearer {access_token}"},
        )
    except httpx2.TimeoutException as exc:
        raise HTTPException(
            504, "Loading models timed out. Check your connection and retry."
        ) from exc
    except httpx2.HTTPError as exc:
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
