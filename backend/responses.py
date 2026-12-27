"""OpenAI Responses API client for Sign in with ChatGPT token-sharing."""

import json
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ValidationError

from backend import chatgpt

router = APIRouter()

MARKER = "Exercise data follows as JSON.\n"
RATE_LIMIT_CODES = {
    "rate_limit_exceeded",
    "usage_limit_reached",
    "subscription_sharing_usage_limit_exceeded",
    "insufficient_quota",
}


def _strict_schema(schema: Any) -> Any:
    """Ensure every object schema sets additionalProperties: false and lists required keys."""
    if isinstance(schema, list):
        return [_strict_schema(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    updated = {key: _strict_schema(value) for key, value in schema.items()}
    if updated.get("type") == "object" and isinstance(updated.get("properties"), dict):
        updated["additionalProperties"] = False
        updated.setdefault("required", list(updated["properties"].keys()))
    return updated


def _split_prompt(prompt: str) -> tuple[str, str]:
    if MARKER in prompt:
        instructions, payload = prompt.split(MARKER, 1)
        return instructions + MARKER, payload
    return prompt, "Return only the JSON object matching the requested schema."


def _parse_sse(text: str) -> list[dict[str, Any]]:
    events = []
    data_lines: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.rstrip("\r")
        if not line:
            if data_lines:
                payload = "\n".join(data_lines).strip()
                data_lines.clear()
                if payload and payload != "[DONE]":
                    try:
                        parsed = json.loads(payload)
                    except json.JSONDecodeError as exc:
                        raise HTTPException(
                            502,
                            "Incomplete assessment. Please retry or use the local check.",
                        ) from exc
                    if isinstance(parsed, dict):
                        events.append(parsed)
            continue
        if line.startswith("data:"):
            data_lines.append(line[5:].lstrip(" "))
    if data_lines:
        payload = "\n".join(data_lines).strip()
        if payload and payload != "[DONE]":
            try:
                parsed = json.loads(payload)
            except json.JSONDecodeError as exc:
                raise HTTPException(
                    502, "Incomplete assessment. Please retry or use the local check."
                ) from exc
            if isinstance(parsed, dict):
                events.append(parsed)
    return events


def _error_from_response(response: httpx.Response) -> tuple[str, str, str]:
    code = ""
    param = ""
    detail = ""
    try:
        body = response.json()
    except ValueError:
        return code, param, response.text.strip()
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            code = str(err.get("code") or "")
            param = str(err.get("param") or "")
            detail = str(err.get("message") or "")
        elif isinstance(body.get("detail"), str):
            detail = body["detail"]
    return code, param, detail


def _raise_for_status(response: httpx.Response) -> None:
    status = response.status_code
    code, param, _ = _error_from_response(response)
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


def _extract_output_text(events: list[dict[str, Any]]) -> str:
    completed = None
    for event in events:
        event_type = event.get("type")
        if event_type == "response.incomplete":
            raise HTTPException(
                502, "Incomplete assessment. Please retry or use the local check."
            )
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
            completed = event
    if not completed:
        raise HTTPException(
            502, "Incomplete assessment. Please retry or use the local check."
        )
    resp = completed.get("response")
    if not isinstance(resp, dict) or resp.get("status") != "completed":
        raise HTTPException(
            502, "Incomplete assessment. Please retry or use the local check."
        )
    output = resp.get("output")
    if not isinstance(output, list):
        raise HTTPException(
            502, "Incomplete assessment. Please retry or use the local check."
        )
    parts: list[str] = []
    for item in output:
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        content = item.get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "refusal":
                raise HTTPException(
                    502, "The model declined to assess this answer. Continue locally."
                )
            if block.get("type") == "output_text" and isinstance(
                block.get("text"), str
            ):
                parts.append(block["text"])
    text = "".join(parts).strip()
    if not text:
        raise HTTPException(
            502, "Incomplete assessment. Please retry or use the local check."
        )
    return text


def _post_responses(
    access_token: str,
    model: str,
    instructions: str,
    user_content: str,
    schema: dict[str, Any] | None,
    schema_name: str,
) -> httpx.Response:
    body: dict[str, Any] = {
        "model": model,
        "instructions": instructions,
        "input": [{"role": "user", "content": user_content}],
        "stream": True,
        "store": False,
    }
    if schema is not None:
        body["text"] = {
            "format": {
                "type": "json_schema",
                "name": schema_name,
                "strict": True,
                "schema": schema,
            }
        }
    try:
        return chatgpt.http.post(
            f"{chatgpt.API_BASE}/responses",
            json=body,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "text/event-stream",
            },
        )
    except httpx.TimeoutException as exc:
        raise HTTPException(
            504, "Assessment timed out. Your local answer is still available."
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            503,
            "OpenAI could not assess this answer. Check connectivity and ChatGPT sign-in or continue locally.",
        ) from exc


def complete[T: BaseModel](model: str, rubric: type[T], prompt: str) -> tuple[str, T]:
    """Call the OpenAI Responses API with stream=true and store=false."""
    access_token, preferred_model = chatgpt.get_access_token()
    requested = model if model and model != chatgpt.AUTO_MODEL else preferred_model
    resolved_model = chatgpt.resolve_model(requested, access_token)
    instructions, user_content = _split_prompt(prompt)
    schema = _strict_schema(rubric.model_json_schema())
    response = _post_responses(
        access_token,
        resolved_model,
        instructions,
        user_content,
        schema,
        rubric.__name__,
    )
    if response.status_code == 400:
        code, param, _ = _error_from_response(response)
        if code == "subscription_sharing_unsupported_capability" and (
            param == "text.format" or param.startswith("text.format")
        ):
            fallback_instructions = (
                instructions
                + "\nReturn only a JSON object matching this schema:\n"
                + json.dumps(schema)
            )
            response = _post_responses(
                access_token,
                resolved_model,
                fallback_instructions,
                user_content,
                None,
                rubric.__name__,
            )
    if not response.is_success:
        _raise_for_status(response)
    events = _parse_sse(response.text)
    raw_text = _extract_output_text(events)
    try:
        parsed = rubric.model_validate_json(raw_text)
    except ValidationError as exc:
        raise HTTPException(
            502, "Incomplete assessment. Please retry or use the local check."
        ) from exc
    return resolved_model, parsed
