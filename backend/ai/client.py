"""OpenAI Responses API client for Sign in with ChatGPT token-sharing."""

import json
from collections.abc import Iterable, Iterator
from typing import Any

import httpx2
from fastapi import HTTPException
from pydantic import BaseModel, ValidationError

from backend.ai import transport
from backend.ai.models import AUTO_MODEL, resolve_model
from backend.auth.accounts import get_access_token

INCOMPLETE = "Incomplete assessment. Please retry or use the local check."
RATE_LIMIT_CODES = {
    "rate_limit_exceeded",
    "usage_limit_reached",
    "subscription_sharing_usage_limit_exceeded",
    "insufficient_quota",
}


def _parse_sse(text: str) -> Iterator[dict[str, Any]]:
    lines = []
    # An empty line flushes an event, including the final one at EOF.
    for line in [*text.splitlines(), ""]:
        if line.startswith("data:"):
            lines.append(line[5:].lstrip(" "))
        elif not line and lines:
            payload = "\n".join(lines).strip()
            lines.clear()
            if not payload or payload == "[DONE]":
                continue
            try:
                event = json.loads(payload)
            except json.JSONDecodeError as exc:
                raise HTTPException(502, INCOMPLETE) from exc
            if isinstance(event, dict):
                yield event


def _error_from_response(response: httpx2.Response) -> tuple[str, str]:
    try:
        body = response.json()
    except ValueError:
        return "", ""
    error = body.get("error") if isinstance(body, dict) else None
    if not isinstance(error, dict):
        return "", ""
    return str(error.get("code") or ""), str(error.get("param") or "")


def _raise_for_status(response: httpx2.Response) -> None:
    status = response.status_code
    code, param = _error_from_response(response)
    if status == 401:
        raise HTTPException(
            401,
            "Your ChatGPT session was rejected. Reconnect from the top right menu.",
        )
    if status == 403:
        raise HTTPException(
            403,
            "Your ChatGPT account cannot use plan access here. Check plan eligibility or reconnect.",
        )
    if status == 429 or code in RATE_LIMIT_CODES:
        raise HTTPException(
            429,
            "ChatGPT usage limit reached. Continue locally or try again later.",
        )
    if status == 400 and param == "model":
        raise HTTPException(
            409,
            "This model is unavailable. Choose another model or continue locally.",
        )
    raise HTTPException(
        503,
        "OpenAI could not assess this answer. Check connectivity and ChatGPT sign-in or continue locally.",
    )


def _extract_output_text(events: Iterable[dict[str, Any]]) -> str:
    completed = None
    for event in events:
        event_type = event.get("type")
        if event_type == "response.incomplete":
            raise HTTPException(502, INCOMPLETE)
        if event_type == "response.failed":
            resp = event.get("response")
            err = resp.get("error") if isinstance(resp, dict) else None
            code = str(err.get("code") or "") if isinstance(err, dict) else ""
            if code in RATE_LIMIT_CODES:
                raise HTTPException(
                    429,
                    "ChatGPT usage limit reached. Continue locally or try again later.",
                )
            raise HTTPException(
                502,
                "Assessment failed before completing. Please retry or continue locally.",
            )
        if event_type == "response.completed":
            completed = event.get("response")
    if not isinstance(completed, dict) or completed.get("status") != "completed":
        raise HTTPException(502, INCOMPLETE)
    output = completed.get("output")
    if not isinstance(output, list):
        raise HTTPException(502, INCOMPLETE)
    parts: list[str] = []
    for item in output:
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        content = item.get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            match block:
                case {"type": "refusal"}:
                    raise HTTPException(
                        502,
                        "The model declined to assess this answer. Continue locally.",
                    )
                case {"type": "output_text", "text": str() as text}:
                    parts.append(text)
    text = "".join(parts).strip()
    if not text:
        raise HTTPException(502, INCOMPLETE)
    return text


def _post_responses(access_token: str, body: dict) -> httpx2.Response:
    try:
        return transport.http.post(
            f"{transport.API_BASE}/responses",
            json=body,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "text/event-stream",
            },
        )
    except httpx2.TimeoutException as exc:
        raise HTTPException(
            504, "Assessment timed out. Your local answer is still available."
        ) from exc
    except httpx2.HTTPError as exc:
        raise HTTPException(
            503,
            "OpenAI could not assess this answer. Check connectivity and ChatGPT sign-in or continue locally.",
        ) from exc


def complete[T: BaseModel](
    model: str, rubric: type[T], instructions: str, data: dict[str, Any]
) -> tuple[str, T]:
    """Call the OpenAI Responses API with stream=true and store=false."""
    access_token, preferred_model = get_access_token()
    requested = model if model and model != AUTO_MODEL else preferred_model
    resolved_model = resolve_model(requested, access_token)
    schema = rubric.model_json_schema()
    body = {
        "model": resolved_model,
        "instructions": instructions,
        "input": [{"role": "user", "content": json.dumps(data)}],
        "stream": True,
        "store": False,
        "text": {
            "format": {
                "type": "json_schema",
                "name": rubric.__name__,
                "strict": True,
                "schema": schema,
            }
        },
    }
    response = _post_responses(access_token, body)
    if response.status_code == 400:
        code, param = _error_from_response(response)
        if code == "subscription_sharing_unsupported_capability" and param.startswith(
            "text.format"
        ):
            # Some plan models support JSON only through instructions.
            del body["text"]
            body["instructions"] = (
                instructions
                + "\nReturn only a JSON object matching this schema:\n"
                + json.dumps(schema)
            )
            response = _post_responses(access_token, body)
    if not response.is_success:
        _raise_for_status(response)
    events = _parse_sse(response.text)
    raw_text = _extract_output_text(events)
    try:
        parsed = rubric.model_validate_json(raw_text)
    except ValidationError as exc:
        raise HTTPException(502, INCOMPLETE) from exc
    return resolved_model, parsed
