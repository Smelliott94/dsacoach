from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

from backend.history import HistoryStore
from backend.learning.assessment import (
    Assessment,
    CodeFeedback,
    GradedCode,
    GradedTrace,
    TraceFeedback,
)
from backend.learning.study import Card, Interview, Rating
from curriculum.store import load_course

course = load_course()
by_id = {unit["id"]: unit for unit in course}


def validate_unit(value: int) -> int:
    if value not in by_id:
        raise ValueError("Unknown concept ID")
    return value


ConceptId = Annotated[int, Field(strict=True), AfterValidator(validate_unit)]


class Event(BaseModel):
    reviewId: str | None = Field(default=None, max_length=64)
    rating: Rating | None = None
    suggestion: Rating | None = None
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
    study: list[Card | Interview] = Field(default_factory=list)
    events: list[Event]
    known: set[ConceptId] = Field(default_factory=set)


def append(store: HistoryStore, event: Event):
    store.append(event.model_dump_json(exclude_none=True), event.reviewId)
