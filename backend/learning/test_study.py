import json
import sqlite3

from fastapi.testclient import TestClient

from backend import app
from backend.ai import client as ai
from backend.history import HistoryStore
from backend.learning import assessment, routes, study


def test_upgrade_preview_idempotency_and_restore(tmp_path, monkeypatch):
    db = tmp_path / "old.db"
    old = {
        "unit": 0,
        "step": 1,
        "result": "pass",
        "answer": "7",
        "traceIndex": 0,
        "time": 1,
    }
    with sqlite3.connect(db) as con:
        con.execute("CREATE TABLE history (event TEXT NOT NULL)")
        con.execute("INSERT INTO history VALUES (?)", (json.dumps(old),))
        con.execute("CREATE TABLE known (unit INTEGER PRIMARY KEY)")
        con.execute("INSERT INTO known VALUES (3)")
    monkeypatch.setattr(routes, "store", HistoryStore(db))
    client = TestClient(app.app)
    before = client.get("/api/history").json()
    assert before == {"version": 1, "events": [old], "known": [3]}

    def grade(model, rubric, instructions, data):
        assert rubric == assessment.TraceGrade
        return model, rubric(score=10, weakness="none", walkthrough="Correct.")

    monkeypatch.setattr(ai, "complete", grade)
    data = {"unit": 0, "step": 1, "answer": "7", "traceIndex": 0, "time": 10}
    preview = client.post("/api/assessment/preview", json=data)
    assert preview.json()["score"] == 10
    assert client.get("/api/history").json() == before
    event = dict(
        **data,
        reviewId="review-one",
        suggestion="Easy",
        rating="Hard",
        result="help",
        assessment=preview.json(),
    )
    for _ in range(2):
        assert client.post("/api/history", json=event).is_success
    for text in ["First", "Updated"]:
        card = {"id": "0:1:0", "text": text}
        assert client.put("/api/study", json=card).is_success
    after = client.get("/api/history").json()
    assert after == {
        "version": 2,
        "events": [old, event],
        "known": [3],
        "study": [card],
    }
    for data in [before, after]:
        assert client.put("/api/history", json=data).is_success
        assert client.get("/api/history").json() == data


def test_generated_problem_and_independent_grading(tmp_path, monkeypatch):
    monkeypatch.setattr(routes, "store", HistoryStore(tmp_path / "db"))
    client = TestClient(app.app)

    def generate(model, rubric, instructions, data):
        if rubric == study.Puzzle:
            return model, rubric(
                prompt="Return the number of entries in the list.",
                constraints="At most 100 numbers",
                reference="def solve(x): return len(x)",
                simple="def solve(x): return sum(1 for _ in x)",
                tests=[
                    study.Example(argument=json.dumps([0] * n), expected=str(n))
                    for n in range(6)
                ],
            )
        assert "Return the number" in data["problem"]["prompt"]
        assert "empty lists" in data["submission"]["explanation"]
        return model, rubric(
            efficiency=True,
            reasoning=False,
            complexity=True,
            edgeCases=True,
            feedback="Explain why this works.",
        )

    monkeypatch.setattr(ai, "complete", generate)
    i = client.post("/api/interview", json={"unit": 0}).json()
    assert i["attempts"] == []
    i["attempts"].append(
        {
            "time": 10,
            "code": i["puzzle"]["reference"],
            "explanation": "Handles empty lists.",
            "passed": True,
            "gaveUp": False,
            "grade": None,
        }
    )
    assert client.put("/api/study", json=i).is_success
    grade = client.post("/api/interview/grade", json=i).json()
    assert grade["reasoning"] is False
    i["attempts"][0]["grade"] = grade
    assert client.put("/api/study", json=i).is_success
    backup = client.get("/api/history").json()
    assert backup == {"version": 2, "events": [], "study": [i]}
    assert client.put("/api/history", json=backup).is_success
    assert client.get("/api/history").json() == backup
    i["puzzle"]["tests"][0]["argument"] = "invalid JSON"
    assert client.put("/api/study", json=i).status_code == 422
    assert client.get("/api/history").json() == backup
