import json
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import app, assessment

URL = "/api/assessment"
ITEM = {
    "unit": 0,
    "step": 0,
    "time": 12345,
    "answer": "A running maximum describes the prefix so far.",
}
MARKS = {
    "correctness": 4,
    "reasoning": 3,
    "complexity": 2,
    "context": 1,
    "fundamental": False,
    "strength": "Clear invariant.",
    "improvement": "Mention the empty input.",
    "follow_up": "What changes for negative numbers?",
    "weakness": "edge cases",
}


CODE_POINTS = {
    "correctness": 6,
    "requirements": 2,
    "efficiency_points": 2,
    "improved_code": "def solve(x):\n    return x",
    "interview_reason": "The same approach is appropriate.",
    "interview_code": "def solve(x):\n    return x",
}


@pytest.fixture
def session(monkeypatch, tmp_path):
    monkeypatch.setattr(app, "store", app.HistoryStore(tmp_path / "history.db"))
    monkeypatch.setattr(assessment, "cli", lambda: "codex")
    monkeypatch.setenv("OPENAI_API_KEY", "fake")
    monkeypatch.setenv("CODEX_API_KEY", "fake")
    replies = {"login": "Logged in using ChatGPT", "review": MARKS}
    calls = []

    def fake(args, **kw):
        assert "OPENAI_API_KEY" not in kw["env"] and "CODEX_API_KEY" not in kw["env"]
        if "login" in args:
            return subprocess.CompletedProcess(args, 0, "", replies["login"])
        calls.append(kw["input"])
        assert "read-only" in args and "--ephemeral" in args and args[-1] == "-"
        assert 'forced_login_method="chatgpt"' in args
        assert kw["timeout"] == 60 and "gpt-6-luna" in args
        schema = json.loads(
            Path(args[args.index("--output-schema") + 1]).read_text(encoding="utf-8")
        )
        assert schema["additionalProperties"] is False
        if replies.get("timeout"):
            raise subprocess.TimeoutExpired(args, 60)
        return subprocess.CompletedProcess(
            args,
            int("error" in replies),
            json.dumps(replies["review"]),
            replies.get("error", ""),
        )

    monkeypatch.setattr(assessment.subprocess, "run", fake)
    return TestClient(app.app), replies, calls


def test_opt_in_and_restore(session):
    client, _, calls = session
    assert client.get(URL + "/status").json()["authentication"] == "chatgpt"
    assert not calls
    response = client.post(URL, json=ITEM)
    assert response.json()["result"] == "pass"
    assert response.json()["assessment"]["score"] == 10
    assert client.post(URL, json=ITEM).json() == response.json()
    assert len(calls) == 1
    backup = client.get("/api/history").json()
    assert backup["events"] == [response.json()]
    assert client.put("/api/history", json=backup).is_success
    assert client.get("/api/history").json() == backup


@pytest.mark.parametrize(
    ("changes", "assisted", "result"),
    [
        ({"complexity": 0}, False, "pass"),
        ({"complexity": 0, "context": 0}, False, "help"),
        ({"correctness": 0, "reasoning": 0}, False, "miss"),
        ({"fundamental": True}, False, "miss"),
        ({}, True, "help"),
    ],
)
def test_recognition(session, changes, assisted, result):
    client, replies, calls = session
    replies["review"] = MARKS | changes
    item = ITEM | {"step": 3, "choice": "Recursion", "assisted": assisted}
    assert client.post(URL, json=item).json()["result"] == result
    assert app.course[0]["recognition"] in calls[0]
    assert "Recursion" in calls[0]


def test_code_has_one_local_grade(session):
    client, replies, calls = session
    replies["review"] = {
        **CODE_POINTS,
        "correctness": 1,
        "behavior": "Returning 0 for [2] misses the maximum of 2.",
        "efficiency": "A constant return uses O(1) time and space.",
        "improvement": "Track the largest value during a scan.",
        "weakness": "implementation",
    }
    item = ITEM | {"step": 2, "answer": "def solve(x):\n    return 0\n"}
    assert client.post(URL, json=item).status_code == 409
    assert client.post(URL, json=ITEM | {"step": 1}).status_code == 422
    assert not calls
    assert client.post("/api/history", json=item | {"result": "miss"}).is_success
    event = client.post(URL, json=item).json()
    assert event["result"] == "miss"
    assert event["assessment"]["improvement"] == replies["review"]["improvement"]
    assert event["assessment"]["score"] == 5
    assert client.get("/api/history").json()["events"] == [event]


@pytest.mark.parametrize(
    ("update", "status"),
    [
        ({"login": "Logged in using an API key"}, 503),
        ({"login": "Not logged in"}, 503),
        ({"review": {}}, 502),
        ({"timeout": True}, 504),
        ({"error": "usage limit reached"}, 429),
        ({"error": "model not supported"}, 409),
        ({"error": "network error"}, 503),
    ],
)
def test_failure_preserves_history(session, update, status):
    client, replies, calls = session
    replies.update(update)
    assert client.post(URL, json=ITEM).status_code == status
    if "login" in update:
        assert not calls
    assert client.get("/api/history").json()["events"] == []


@pytest.mark.parametrize(("step", "problem"), [(2, "base"), (4, "variant")])
def test_code_only_review(session, step, problem):
    client, replies, calls = session
    exercise = app.course[1][problem]
    item = ITEM | {"unit": 1, "step": step, "answer": exercise["code"]}
    assert client.post("/api/history", json=item | {"result": "pass"}).is_success
    replies["review"] = {
        **CODE_POINTS,
        "improved_code": exercise["code"],
        "interview_code": exercise["code"],
        "behavior": "The base case stops the recursive descent.",
        "efficiency": "Each pending call occupies a stack frame.",
        "improvement": "The current approach is sound.",
        "weakness": "none",
    }
    event = client.post(URL, json=item).json()
    assert event["result"] == "pass"
    assert event["assessment"] == replies["review"] | {
        "model": assessment.DEFAULT_MODEL,
        "score": 10,
    }
    instructions, payload = calls[0].split("Exercise data follows as JSON.\n")
    assert "Code alone is a complete submission" in instructions
    assert "Award correctness" not in instructions
    assert json.loads(payload) == {
        "question": exercise["prompt"],
        "code": item["answer"],
        "local_test_result": "passed",
    }
    backup = client.get("/api/history").json()
    assert client.put("/api/history", json=backup).is_success
    assert client.get("/api/history").json()["events"] == [event]


def test_code_rejects_written_rubric_but_preserves_old_reviews(session):
    client, _, _ = session
    item = ITEM | {"step": 2, "answer": "def solve(x): return 0"}
    attempt = item | {"result": "miss"}
    assert client.post("/api/history", json=attempt).is_success
    assert client.post(URL, json=item).status_code == 502
    assert client.get("/api/history").json()["events"] == [attempt]
    legacy = attempt | {
        "assessment": {
            **{k: v for k, v in MARKS.items() if k != "context"},
            "limitations": 1,
            "model": assessment.DEFAULT_MODEL,
            "score": 10,
        }
    }
    assert client.put(
        "/api/history", json={"version": 1, "events": [legacy]}
    ).is_success
    assert client.get("/api/history").json()["events"] == [legacy]


def test_explain_uses_visible_question_and_accepts_other_invariants(session):
    client, _, calls = session
    answer = "I scan to count zeros. Each zero increments the count for the prefix so far. O(n) time and O(1) space."
    assert client.post(URL, json=ITEM | {"answer": answer}).is_success
    instructions, data = calls[0].split("Exercise data follows as JSON.\n")
    task = app.course[0]["explain"]
    assert json.loads(data)["question"] == " ".join(
        [task["title"], task["instructions"], task["example"]]
    )
    assert "Accept a general guarantee or any valid example" in instructions
    assert "Credit an implicit invariant" in instructions


@pytest.mark.parametrize("step", [0, 1, 3])
def test_optional_feedback_preserves_local_attempt(session, step):
    client, replies, calls = session
    item = ITEM | {"step": step, "feedback_only": True}
    attempt = ITEM | {"step": step, "result": "miss"}
    if step == 3:
        item["choice"] = "Recursion"
        attempt["answer"] = "Recursion — " + item["answer"]
    if step == 1:
        attempt["traceIndex"] = 2
        item["answer"] = attempt["answer"] = "4"
        replies["review"] = {
            "score": 0,
            "walkthrough": "The third value is 6, so best becomes 6.",
            "weakness": "mechanism",
        }
    assert client.post(URL, json=item).status_code == 409
    assert client.post("/api/history", json=attempt).is_success
    assert client.post(URL, json=item | {"answer": "changed"}).status_code == 409
    assert not calls
    event = client.post(URL, json=item).json()
    assert event["result"] == "miss"
    assert event["time"] == attempt["time"]
    assert event["answer"] == attempt["answer"]
    assert event["assessment"]["model"] == assessment.DEFAULT_MODEL
    assert client.post(URL, json=item).json() == event
    assert len(calls) == 1
    if step == 1:
        data = json.loads(calls[0].split("Exercise data follows as JSON.\n")[1])
        assert data["case"] == app.course[0]["checkpoint"]["cases"][2]
    assert client.get("/api/history").json()["events"] == [event]


@pytest.mark.parametrize("step", [2, 4])
def test_preview_grade_with_examples_does_not_submit(session, step):
    client, replies, calls = session
    code = app.course[0]["base" if step == 2 else "variant"]["code"]
    replies["review"] = CODE_POINTS | {
        "behavior": "A larger value replaces the running maximum.",
        "efficiency": "One pass with constant storage.",
        "weakness": "none",
        "improvement": "Keep the running maximum.",
        "improved_code": code,
        "interview_code": code,
    }
    draft = {"unit": 0, "step": step, "answer": code}
    response = client.post(URL + "/code", json=draft)
    assert response.json()["score"] == 10
    assert response.json()["improved_code"] == response.json()["interview_code"] == code
    assert "Code alone is a complete submission" in calls[0]
    assert "interview_reason" in calls[0]
    assert client.get("/api/history").json()["events"] == []
    replies["review"]["interview_code"] = "def solve("
    assert client.post(URL + "/code", json=draft).status_code == 502
    assert client.get("/api/history").json()["events"] == []


def test_grade_trace_directly(session):
    client, replies, calls = session
    replies["review"] = {
        "walkthrough": "The first three values have maximum 8.",
        "score": 10,
        "weakness": "none",
    }
    response = client.post(URL, json=ITEM | {"step": 1, "traceIndex": 1, "answer": "8"})
    assert response.json()["result"] == "pass"
    assert response.json()["assessment"]["score"] == 10
    assert "alone is a complete answer" in calls[0]
    assert (
        json.loads(calls[0].split("Exercise data follows as JSON.\n")[1])["case"][
            "answer"
        ]
        == 8
    )
    assert client.get("/api/history").json()["events"] == [response.json()]
