from contextlib import contextmanager
from threading import Lock
from typing import Annotated, Literal

import turso_serverless
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from pydantic import AfterValidator, BaseModel, Field

from backend import assessment, chatgpt, responses
from backend import study as learning
from backend.assessment import (
    Assessment,
    CodeFeedback,
    GradedCode,
    GradedTrace,
    TraceFeedback,
)
from backend.history import HistoryStore
from backend.runtime import DIST, LOCAL_HOSTS, ROOT, Assets
from curriculum.formatting import format_python
from curriculum.store import load_course

store = HistoryStore.configured(ROOT)
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(chatgpt.router)
app.include_router(responses.router)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)
course = load_course()
by_id = {unit["id"]: unit for unit in course}


@app.exception_handler(turso_serverless.Error)
async def turso_error(request: Request, exc: turso_serverless.Error):
    return JSONResponse(
        status_code=503,
        content={
            "detail": "Turso is unavailable. Check your connection and database credentials, then reload."
        },
    )


def validate_unit(value: int) -> int:
    if value not in by_id:
        raise ValueError("Unknown concept ID")
    return value


ConceptId = Annotated[int, Field(strict=True), AfterValidator(validate_unit)]


class Event(BaseModel):
    reviewId: str | None = Field(default=None, max_length=64)
    rating: learning.Rating | None = None
    suggestion: learning.Rating | None = None
    assisted: bool | None = None
    tested: bool | None = None
    practiceOnly: bool | None = None
    unit: ConceptId
    step: int = Field(ge=0, le=4)
    result: Literal["pass", "help", "miss", "note"]
    time: int = Field(ge=0, le=4102444800000)
    answer: str = Field(max_length=100000)
    traceIndex: int | None = Field(default=None, ge=0)
    assessment: (
        Assessment | GradedCode | GradedTrace | CodeFeedback | TraceFeedback | None
    ) = None


class KnownConcept(BaseModel):
    unit: ConceptId
    known: bool


class Backup(BaseModel):
    version: Literal[1, 2]
    study: list[learning.Card | learning.Interview] = Field(default_factory=list)
    events: list[Event]
    known: set[ConceptId] = Field(default_factory=set)


@app.middleware("http")
async def local(request: Request, call_next):
    if request.method != "GET" and (
        request.headers.get("content-type") != "application/json"
        or request.headers.get("sec-fetch-site", "same-origin") != "same-origin"
    ):
        from fastapi.responses import Response

        return Response(status_code=403)
    response = await call_next(request)
    if request.url.path.startswith(("/auth/", "/api/auth/", "/api/assessment/status")):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    return response


class Draft(BaseModel):
    code: str = Field(max_length=100000)


@app.post("/api/format")
def format_draft(draft: Draft):
    return {"code": format_python(draft.code)}


@app.get("/api/course")
def lessons():
    return course


@app.post("/api/storage/status")
def storage_status():
    return JSONResponse(store.details(), headers={"Cache-Control": "no-store"})


@app.get("/api/history")
def history():
    events, known, records = store.snapshot(True)
    backup = {"version": 1, "events": events}
    if records or any(e.get("reviewId") for e in events):
        backup.update(version=2, study=records)
    if known:
        backup["known"] = known
    if store.url:
        backup["storage"] = "turso"
    return backup


@app.put("/api/known")
def set_known(item: KnownConcept):
    store.set_known(item.unit, item.known)
    return True


@app.post("/api/history")
def record(event: Event):
    store.append(event.model_dump_json(exclude_none=True), event.reviewId)
    return True


@app.put("/api/history")
def restore(backup: Backup):
    store.replace(
        (e.model_dump_json(exclude_none=True) for e in backup.events),
        backup.known,
        {r.id: r.model_dump_json() for r in backup.study},
    )
    return True


review_lock = Lock()


@contextmanager
def exclusive_review():
    if not review_lock.acquire(blocking=False):
        raise HTTPException(409, "An assessment is already running.")
    try:
        yield
    finally:
        review_lock.release()


@app.put("/api/study")
def save_study(record: learning.Card | learning.Interview):
    store.save_study(record.id, record.model_dump_json())
    return True


@app.post("/api/interview")
def generate(item: learning.Generate):
    if item.unit not in by_id:
        raise HTTPException(422, "Unknown topic")
    with exclusive_review():
        return learning.generate(item, by_id[item.unit]["title"])


@app.post("/api/interview/grade")
def interview_grade(item: learning.Interview):
    if not item.attempts or not item.attempts[-1].explanation.strip():
        raise HTTPException(422, "Include your explanation")
    with exclusive_review():
        return learning.grade(item)


@app.post("/api/assessment/preview")
def preview(item: assessment.Submission):
    unit = by_id.get(item.unit)
    if (
        not unit
        or not item.answer.strip()
        or (
            item.step == 1
            and (
                item.traceIndex is None
                or item.traceIndex >= len(unit["checkpoint"]["cases"])
            )
        )
    ):
        raise HTTPException(422, "Check the exercise and answer.")
    with exclusive_review():
        return assessment.evaluate(item, unit, trace_index=item.traceIndex)


@app.post("/api/assessment/code")
def grade_draft(item: assessment.CodeDraft) -> GradedCode:
    """Preview a grade without creating a submission or altering progress."""
    if item.unit not in by_id or not item.answer.strip():
        raise HTTPException(422, "Choose a lesson and enter code.")
    with exclusive_review():
        return assessment.evaluate(item, by_id[item.unit], item.test_result)


@app.post("/api/assessment", response_model_exclude_none=True)
def assess(item: assessment.Submission) -> Event:
    if item.unit not in by_id or not item.answer.strip():
        raise HTTPException(422, "Choose a lesson and enter an answer.")
    if (
        item.step == 1
        and not item.feedback_only
        and (
            item.traceIndex is None
            or item.traceIndex >= len(by_id[item.unit]["checkpoint"]["cases"])
        )
    ):
        raise HTTPException(422, "Choose a valid trace input.")
    if item.step == 3 and item.choice not in {u["title"] for u in course}:
        raise HTTPException(422, "Select an approach first.")
    if item.step != 3 and item.choice:
        raise HTTPException(422, "Unexpected approach.")
    with exclusive_review():
        previous = store.find(item.time, item.unit, item.step)
        coding = item.step in (2, 4)
        answer = f"{item.choice} — {item.answer}" if item.choice else item.answer
        if previous:
            event = Event.model_validate_json(previous[1])
            if event.answer != answer or (
                item.step == 1
                and not item.feedback_only
                and item.traceIndex != event.traceIndex
            ):
                raise HTTPException(409, "Submission changed. Please retry.")
            legacy_review = (
                coding and not isinstance(event.assessment, GradedCode)
            ) or (item.step == 1 and isinstance(event.assessment, TraceFeedback))
            if event.assessment and not (item.feedback_only and legacy_review):
                return event
            if item.step == 1 and (
                event.traceIndex is None
                or event.traceIndex >= len(by_id[item.unit]["checkpoint"]["cases"])
            ):
                raise HTTPException(409, "The original trace input is unavailable.")
        elif coding or item.feedback_only:
            raise HTTPException(
                409, "No matching saved submission. Reload your history."
            )
        else:
            event = Event(
                unit=item.unit,
                step=item.step,
                time=item.time,
                traceIndex=item.traceIndex if item.step == 1 else None,
                result="miss",
                answer=answer,
            )
        event.assessment = assessment.evaluate(
            item,
            by_id[item.unit],
            ("failed" if event.result == "miss" else "passed") if coding else None,
            trace_index=event.traceIndex,
        )
        if not previous:
            event.result = assessment.outcome(event.assessment, item.assisted)
            record(event)
        elif not store.update(previous, event.model_dump_json(exclude_none=True)):
            raise HTTPException(
                409, "History changed during review. Reload to continue."
            )
        return event


app.mount("/", Assets(directory=DIST / "site", html=True, check_dir=False))
