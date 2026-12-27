from contextlib import contextmanager
from threading import Lock

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from backend.history import HistoryStore
from backend.learning import assessment, records, study
from backend.learning.records import Backup, Event, KnownConcept
from backend.learning.review import review_submission, valid_trace
from backend.runtime import ROOT
from curriculum.formatting import format_python

router = APIRouter()
store = HistoryStore.configured(ROOT)


class Draft(BaseModel):
    code: str = Field(max_length=100000)


@router.post("/api/format")
def format_draft(draft: Draft):
    return {"code": format_python(draft.code)}


@router.get("/api/course")
def lessons():
    return records.course


@router.post("/api/storage/status")
def storage_status():
    return JSONResponse(store.details(), headers={"Cache-Control": "no-store"})


@router.get("/api/history")
def history():
    events, known, study_records = store.snapshot(True)
    backup = {"version": 1, "events": events}
    if study_records or any(e.get("reviewId") for e in events):
        backup.update(version=2, study=study_records)
    if known:
        backup["known"] = known
    if store.url:
        backup["storage"] = "turso"
    return backup


@router.put("/api/known")
def set_known(item: KnownConcept):
    store.set_known(item.unit, item.known)
    return True


@router.post("/api/history")
def record(event: Event):
    records.append(store, event)
    return True


@router.put("/api/history")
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


@router.put("/api/study")
def save_study(record: study.Card | study.Interview):
    store.save_study(record.id, record.model_dump_json())
    return True


@router.post("/api/interview")
def generate(item: study.Generate):
    if item.unit not in records.by_id:
        raise HTTPException(422, "Unknown topic")
    with exclusive_review():
        return study.generate(item, records.by_id[item.unit]["title"])


@router.post("/api/interview/grade")
def interview_grade(item: study.Interview):
    if not item.attempts or not item.attempts[-1].explanation.strip():
        raise HTTPException(422, "Include your explanation")
    with exclusive_review():
        return study.grade(item)


def answer_unit(item: assessment.Answer, message: str):
    unit = records.by_id.get(item.unit)
    if unit is None or not item.answer.strip():
        raise HTTPException(422, message)
    return unit


@router.post("/api/assessment/preview")
def preview(item: assessment.Submission):
    message = "Check the exercise and answer."
    unit = answer_unit(item, message)
    if item.step == 1 and not valid_trace(unit, item.traceIndex):
        raise HTTPException(422, message)
    with exclusive_review():
        return assessment.evaluate(item, unit, trace_index=item.traceIndex)


@router.post("/api/assessment/code")
def grade_draft(item: assessment.CodeDraft) -> assessment.GradedCode:
    """Preview a grade without creating a submission or altering progress."""
    unit = answer_unit(item, "Choose a lesson and enter code.")
    with exclusive_review():
        return assessment.evaluate(item, unit, item.test_result)


@router.post("/api/assessment", response_model_exclude_none=True)
def assess(item: assessment.Submission) -> Event:
    unit = answer_unit(item, "Choose a lesson and enter an answer.")
    if (
        item.step == 1
        and not item.feedback_only
        and not valid_trace(unit, item.traceIndex)
    ):
        raise HTTPException(422, "Choose a valid trace input.")
    if item.step == 3 and item.choice not in {u["title"] for u in records.course}:
        raise HTTPException(422, "Select an approach first.")
    if item.step != 3 and item.choice:
        raise HTTPException(422, "Unexpected approach.")
    with exclusive_review():
        return review_submission(store, item, unit)
