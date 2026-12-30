from fastapi.testclient import TestClient

from backend import app
from backend.history import HistoryStore
from backend.learning import records, routes


def test_backup(tmp_path, monkeypatch):
    monkeypatch.setattr(
        routes, "store", HistoryStore(tmp_path / "nested" / "history.db")
    )
    client = TestClient(app.app)
    url = "/api/history"
    event = {"unit": 1, "step": 2, "time": 100, "result": "pass", "answer": "return x"}
    assert client.post(url, json=event).is_success
    assert (
        client.post(
            url, json=event, headers={"sec-fetch-site": "cross-site"}
        ).status_code
        == 403
    )
    old = client.get(url).json()
    assert old == {"version": 1, "events": [event]}
    assert client.put(url, json={"version": 1, "events": [{}]}).status_code == 422
    assert client.get(url).json() == old
    assert client.put(url, json={"version": 1, "events": []}).is_success
    assert not client.get(url).json()["events"]
    assert client.put(url, json=old).is_success
    assert client.get(url).json() == old


def test_course():
    assert len({u["phase"] for u in records.course}) >= 15
    assert len(records.course) * 5 >= 200
    for unit in records.course:
        for key in ["base", "variant"]:
            p = unit[key]
            assert len(p["tests"]) >= 3 and p["frames"]
            assert p["frames"][-1]["state"].get("return") == repr(p["tests"][0][1]), (
                unit["title"]
            )


def test_offline_assets():
    from backend.runtime import check_build, runner, worker_version

    check_build()

    runtime = TestClient(runner)
    site = TestClient(app.app)
    assert site.get("/").status_code == 200
    assert site.get("/api/course").json() == records.course
    assert site.get("/runtime/runner.js").status_code == 404
    assert runtime.get("/api/history").status_code == 404
    for name in ("frame.html", "frame.js", "runtime-config.js"):
        response = runtime.get("/" + name)
        assert response.status_code == 200
        assert "immutable" not in response.headers.get("cache-control", "")
    version = worker_version()
    assert f"/{version}/runner.js" in runtime.get("/runtime-config.js").text
    for name in (
        "grade.py",
        "runner.js",
        "pyodide.js",
        "pyodide.asm.js",
        "pyodide.asm.wasm",
        "python_stdlib.zip",
        "pyodide-lock.json",
    ):
        response = runtime.get(f"/{version}/{name}")
        assert response.status_code == 200
        assert "immutable" in response.headers["cache-control"]
        assert "content-security-policy" in response.headers
        if name.endswith(".wasm"):
            assert response.headers["content-type"] == "application/wasm"
            assert response.headers["content-encoding"] == "gzip"
            assert response.headers["vary"] == "Accept-Encoding"
            plain = runtime.get(
                f"/{version}/{name}", headers={"Accept-Encoding": "identity"}
            )
            assert "content-encoding" not in plain.headers
            assert plain.content == response.content


def test_ruff_format():
    from curriculum.formatting import format_python

    client = TestClient(app.app)
    code = "def solve(x): return x+1"
    assert client.post("/api/format", json={"code": code}).json() == {
        "code": "def solve(x):\n    return x + 1\n"
    }
    assert client.post("/api/format", json={"code": "if"}).json() == {"code": None}
    for unit in records.course:
        for key in ("base", "variant"):
            problem = unit[key]
            assert format_python(problem["code"]) == problem["code"]
            calls = "\n".join(problem["calls"]) + "\n"
            assert format_python(calls) == calls
            lines = problem["code"].splitlines()
            assert all(lines[f["line"] - 1].strip() for f in problem["frames"])


def test_known_concepts(tmp_path, monkeypatch):
    monkeypatch.setattr(routes, "store", HistoryStore(tmp_path / "history.db"))
    client = TestClient(app.app)
    old = client.get("/api/history").json()
    for known in (True, True, False):
        assert client.put("/api/known", json={"unit": 0, "known": known}).is_success
        snapshot = client.get("/api/history").json()
        if known:
            assert snapshot == {**old, "known": [0]}
            backup = snapshot
        else:
            assert snapshot == old
    assert client.put("/api/history", json=backup).is_success
    assert client.get("/api/history").json() == backup
    assert client.put("/api/history", json={**old, "known": [-1]}).status_code == 422
    assert client.put("/api/history", json=old).is_success
    assert client.get("/api/history").json() == old


def test_worked_examples():
    for unit in records.course:
        for kind in ("base", "variant"):
            task = unit[kind]
            notes = task["exampleNotes"]
            assert len(notes) == 3 and all(note.strip() for note in notes)
            inputs = [value for value, _ in task["tests"][:3]]
            assert len(set(map(repr, inputs))) == 3
            assert task["frames"][0]["state"]["x"] == repr(inputs[0])
            assert inputs[0] != task["tests"][0][1]


def test_compaction_examples_show_the_edit():
    unit = next(u for u in records.course if u["title"] == "In-place compaction")
    assert unit["base"]["tests"][0] == [[0, 3, 0, 2], [3, 2, 0, 0]]
    assert unit["variant"]["tests"][0] == [[1, 1, 2, 2, 1], [1, 2, 1]]


def test_storage_status(tmp_path, monkeypatch):
    monkeypatch.setattr(routes, "store", HistoryStore(tmp_path / "progress.sqlite"))
    client = TestClient(app.app)
    response = client.post("/api/storage/status", json={})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert body["engine"] == "SQLite"
    assert body["database"] == "progress.sqlite"
    assert body["connected"] is True
    assert isinstance(body["latencyMs"], int)
    assert body["events"] == 0 and body["study"] == 0 and body["known"] == 0
    assert "token" not in body and "url" not in body
