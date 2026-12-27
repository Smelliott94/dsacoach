import json

import pytest
from fastapi.testclient import TestClient

from backend import app
from backend.history import HistoryStore
from backend.learning import records, routes
from curriculum.__main__ import compile_units, export_units
from curriculum.store import load_course, save_course


def test_export_import(tmp_path):
    path = tmp_path / "course.sqlite"
    original = [{**records.by_id[0], "prerequisite": None}]
    source = json.dumps(list(export_units(original)))
    save_course(compile_units(source), path)
    assert load_course(path) == original


def test_import_rollback_and_reorder(tmp_path):
    path = tmp_path / "course.sqlite"
    first = {**records.by_id[0], "prerequisite": None, "position": 10}
    second = {**first, "id": 901, "title": "New", "position": 5}
    save_course([first], path)
    with pytest.raises(ValueError, match="Duplicate"):
        save_course([second, first], path)
    assert load_course(path) == [first]
    save_course([second], path)
    assert load_course(path) == [second, first]
    with pytest.raises(ValueError, match="prerequisite"):
        save_course([{**first, "prerequisite": 902}], path, update=True)
    with pytest.raises(ValueError, match="cyclic"):
        save_course(
            [{**first, "prerequisite": 901}, {**second, "prerequisite": 0}],
            path,
            update=True,
        )
    assert load_course(path) == [second, first]
    revised = {**first, "position": 0, "lesson": "Updated"}
    save_course([revised], path, update=True)
    assert load_course(path) == [revised, second]


def test_sparse_history_ids(tmp_path, monkeypatch):
    monkeypatch.setattr(routes, "store", HistoryStore(tmp_path / "history.sqlite"))
    monkeypatch.setattr(records, "by_id", {901: {**records.by_id[0], "id": 901}})
    client = TestClient(app.app)
    event = {"unit": 901, "step": 1, "time": 5, "result": "pass", "answer": "7"}
    backup = {"version": 1, "events": [event], "known": [901]}
    assert client.put("/api/history", json=backup).is_success
    assert client.post("/api/history", json={**event, "unit": 0}).status_code == 422
    assert client.put("/api/history", json={**backup, "known": [0]}).status_code == 422
    assert client.get("/api/history").json() == backup
