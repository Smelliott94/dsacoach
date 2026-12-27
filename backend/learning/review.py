from fastapi import HTTPException

from backend.history import HistoryStore
from backend.learning import assessment
from backend.learning.assessment import GradedCode, TraceFeedback
from backend.learning.records import Event, append


def valid_trace(unit, index):
    return index is not None and 0 <= index < len(unit["checkpoint"]["cases"])


def review_submission(
    store: HistoryStore, item: assessment.Submission, unit: dict
) -> Event:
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
        legacy_review = (coding and not isinstance(event.assessment, GradedCode)) or (
            item.step == 1 and isinstance(event.assessment, TraceFeedback)
        )
        if event.assessment and not (item.feedback_only and legacy_review):
            return event
        if item.step == 1 and not valid_trace(unit, event.traceIndex):
            raise HTTPException(409, "The original trace input is unavailable.")
    elif coding or item.feedback_only:
        raise HTTPException(409, "No matching saved submission. Reload your history.")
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
        unit,
        ("failed" if event.result == "miss" else "passed") if coding else None,
        trace_index=event.traceIndex,
    )
    if not previous:
        event.result = assessment.outcome(event.assessment, item.assisted)
        append(store, event)
    elif not store.update(previous, event.model_dump_json(exclude_none=True)):
        raise HTTPException(409, "History changed during review. Reload to continue.")
    return event
