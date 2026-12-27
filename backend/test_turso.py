import json
import sqlite3
from urllib.error import URLError

import pytest
import turso_serverless
from fastapi.testclient import TestClient

from backend import app
from backend.history import HistoryStore
from backend.learning import routes

URL = "turso://practice-example.turso.io"


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    for name in ("COACH_DB", "TURSO_DATABASE_URL", "TURSO_AUTH_TOKEN"):
        monkeypatch.delenv(name, raising=False)


def test_configuration(tmp_path, monkeypatch):
    local = HistoryStore.configured(tmp_path)
    assert not local.url and local.path == tmp_path / "personal_progress.sqlite"
    with pytest.raises(ValueError, match="Configure Turso"):
        local.upload()
    (tmp_path / ".env").write_text(f"TURSO_DATABASE_URL={URL}\n")
    with pytest.raises(ValueError, match="both"):
        HistoryStore.configured(tmp_path)
    monkeypatch.setenv("TURSO_AUTH_TOKEN", "token")
    assert HistoryStore.configured(tmp_path).url == URL
    monkeypatch.setenv("COACH_DB", str(tmp_path / "test.db"))
    override = HistoryStore.configured(tmp_path)
    assert not override.url and override.path == tmp_path / "test.db"


@pytest.fixture
def remote(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text(
        f"TURSO_DATABASE_URL={URL}\nTURSO_AUTH_TOKEN=token\n"
    )

    def connect(url, *, auth_token, isolation_level):
        assert url == URL and auth_token == "token"
        return sqlite3.connect(
            tmp_path / "remote.sqlite", isolation_level=isolation_level
        )

    monkeypatch.setattr(turso_serverless, "connect", connect)
    return HistoryStore.configured(tmp_path)


def test_upload_and_shared_progress(tmp_path, remote):
    local = HistoryStore(remote.path)
    local.replace(
        (
            json.dumps(
                {"time": i, "unit": 1, "step": 2, "result": "pass", "answer": "≤"}
            )
            for i in range(101)
        ),
        [2, 4],
    )
    before = local.path.read_bytes()
    assert remote.upload() == (101, 2)
    other = HistoryStore.configured(tmp_path)
    assert other.snapshot() == local.snapshot()
    with pytest.raises(ValueError, match="already"):
        remote.upload()
    previous = other.find(70, 1, 2)
    assert remote.update(previous, previous[1].replace("pass", "miss"))
    assert not other.update(previous, previous[1])
    other.set_known(2, False)
    other.append('{"result":"note"}')
    events, known = remote.snapshot()
    assert events[70]["result"] == "miss" and len(events) == 102
    assert known == [4]
    assert local.path.read_bytes() == before


def test_upload_refuses_known_only_and_rolls_back(remote):
    HistoryStore(remote.path).replace(['{"answer":"ok"}'], [1])
    remote.set_known(3, True)
    with pytest.raises(ValueError, match="already"):
        remote.upload()
    assert remote.snapshot() == ([], [3])
    remote.set_known(3, False)
    with remote.connection() as con:
        con.execute(
            "CREATE TRIGGER reject BEFORE INSERT ON known BEGIN SELECT RAISE(ABORT,'reject'); END"
        )
    with pytest.raises(sqlite3.IntegrityError):
        remote.upload()
    assert remote.snapshot() == ([], [])


def test_cloud_api(remote, monkeypatch):
    monkeypatch.setattr(routes, "store", remote)
    client = TestClient(app.app)
    backup = {"version": 1, "events": [], "known": [1]}
    assert client.put("/api/history", json=backup).is_success
    assert client.get("/api/history").json() == {**backup, "storage": "turso"}
    assert not remote.path.exists()


def test_network_failure_never_falls_back(tmp_path, monkeypatch):
    def offline(request):
        assert request.full_url.startswith("https://practice-example.turso.io/")
        assert request.get_header("Authorization") == "Bearer private"
        raise URLError("offline")

    monkeypatch.setattr("urllib.request.urlopen", offline)
    remote = HistoryStore(tmp_path / "missing.sqlite", url=URL, token="private")
    monkeypatch.setattr(routes, "store", remote)
    response = TestClient(app.app).get("/api/history")
    assert response.status_code == 503 and "private" not in response.text
    assert not remote.path.exists()


def test_upload_preserves_cards_with_no_attempts(remote):
    local = HistoryStore(remote.path)
    local.save_study("0:1:0", '{"id":"0:1:0","text":"Card answer"}')
    assert remote.upload() == (0, 0)
    assert remote.snapshot(True) == local.snapshot(True)
    with pytest.raises(ValueError, match="already"):
        remote.upload()
