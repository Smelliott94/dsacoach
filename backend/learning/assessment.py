"""Optional AI reviews for written, trace and coding exercises."""

import ast
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.ai import client
from backend.ai.models import AUTO_MODEL
from backend.learning.prompts import prompt
from backend.learning.schemas import Strict

Model = Annotated[str, Field(min_length=1, max_length=128)]


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    unit: int = Field(ge=0, strict=True)
    answer: str = Field(min_length=1, max_length=20000)
    model: Model = AUTO_MODEL


class Submission(Answer):
    step: Literal[0, 1, 2, 3, 4]
    time: int = Field(gt=0, le=4102444800000)
    choice: str = Field(default="", max_length=100)
    traceIndex: int | None = Field(default=None, ge=0)
    assisted: bool = False
    feedback_only: bool = False


class CodeDraft(Answer):
    step: Literal[2, 4]
    test_result: Literal["passed", "failed"] | None = None


class Rubric(Strict):
    correctness: int = Field(ge=0, le=4)
    reasoning: int = Field(ge=0, le=3)
    complexity: int = Field(ge=0, le=2)
    limitations: int = Field(ge=0, le=1)
    fundamental: bool
    strength: str = Field(min_length=1, max_length=600)
    improvement: str = Field(min_length=1, max_length=600)
    follow_up: str = Field(min_length=1, max_length=300)
    weakness: Literal[
        "none",
        "mechanism",
        "pattern selection",
        "invariant",
        "time complexity",
        "space complexity",
        "edge cases",
        "implementation",
    ]


class WrittenReview(Rubric):
    # Keep the old field name in history, but never ask the model to grade limitations.
    limitations: int = Field(alias="context", ge=0, le=1)


class TraceReview(Strict):
    walkthrough: str = Field(min_length=1, max_length=800)
    weakness: Literal["none", "mechanism", "invariant", "implementation"]


class TraceFeedback(TraceReview):
    model: Model


class TraceGrade(TraceReview):
    score: int = Field(ge=0, le=10)


class GradedTrace(TraceGrade):
    model: Model


class CodeReview(Strict):
    behavior: str = Field(min_length=1, max_length=600)
    efficiency: str = Field(min_length=1, max_length=600)
    improvement: str = Field(max_length=600)
    weakness: Literal[
        "none", "implementation", "time complexity", "space complexity", "edge cases"
    ]


class CodeFeedback(CodeReview):
    model: Model


class CodeGrade(CodeReview):
    improvement: str = Field(min_length=1, max_length=600)
    improved_code: str = Field(min_length=1, max_length=6000)
    interview_reason: str = Field(min_length=1, max_length=900)
    interview_code: str = Field(min_length=1, max_length=6000)
    correctness: int = Field(ge=0, le=6)
    requirements: int = Field(ge=0, le=2)
    efficiency_points: int = Field(ge=0, le=2)

    @field_validator("improved_code", "interview_code")
    @classmethod
    def check_example(cls, source):
        # Parse model output for display only. Never run it on the server.
        try:
            tree = ast.parse(source)
        except (SyntaxError, RecursionError) as exc:
            raise ValueError("Invalid Python example") from exc
        if not any(
            isinstance(node, ast.FunctionDef) and node.name == "solve"
            for node in tree.body
        ):
            raise ValueError("Missing solve function")
        return source


class GradedCode(CodeGrade):
    model: Model
    score: int = Field(ge=0, le=10)


class Assessment(Rubric):
    model: Model
    score: int = Field(ge=0, le=10)


def evaluate(item, unit, local_result=None, trace_index=None):
    rubric = {1: TraceGrade, 2: CodeGrade, 4: CodeGrade}.get(item.step, WrittenReview)
    instructions, data = prompt(item, unit, local_result, trace_index)
    model, marks = client.complete(item.model, rubric, instructions, data)
    if isinstance(marks, TraceGrade):
        return GradedTrace(**marks.model_dump(), model=model)
    if isinstance(marks, CodeGrade):
        if local_result == "failed":
            marks.correctness = min(marks.correctness, 5)
        score = marks.correctness + marks.requirements + marks.efficiency_points
        return GradedCode(**marks.model_dump(), model=model, score=score)
    score = marks.correctness + marks.reasoning + marks.complexity + marks.limitations
    return Assessment(**marks.model_dump(), model=model, score=score)


def outcome(review, assisted):
    if (isinstance(review, Assessment) and review.fundamental) or review.score < 5:
        return "miss"
    if assisted or review.score < 8:
        return "help"
    return "pass"
