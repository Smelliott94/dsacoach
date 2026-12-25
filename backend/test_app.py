from fastapi.testclient import TestClient

from backend import app


def test_backup(tmp_path, monkeypatch):
    monkeypatch.setattr(
        app, "store", app.HistoryStore(tmp_path / "nested" / "history.db")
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
    assert len({u["phase"] for u in app.course}) == 15
    assert len(app.course) * 5 >= 200
    for unit in app.course:
        for key in ["base", "variant"]:
            p = unit[key]
            assert len(p["tests"]) >= 3 and p["frames"]
            assert p["frames"][-1]["state"].get("return") == repr(p["tests"][0][1]), (
                unit["title"]
            )


def test_offline_assets():
    from backend.runtime import check_build, runner

    check_build()

    runtime = TestClient(runner)
    site = TestClient(app.app)
    assert site.get("/").status_code == 200
    assert site.get("/api/course").json() == app.course
    assert site.get("/runtime/runner.js").status_code == 404
    assert runtime.get("/api/history").status_code == 404
    for name in (
        "frame.html",
        "frame.js",
        "grade.py",
        "runner.js",
        "pyodide.js",
        "pyodide.asm.js",
        "pyodide.asm.wasm",
        "python_stdlib.zip",
        "pyodide-lock.json",
    ):
        response = runtime.get("/" + name)
        assert response.status_code == 200
        assert "content-security-policy" in response.headers
        if name.endswith(".wasm"):
            assert response.headers["content-type"] == "application/wasm"


def test_ruff_format():
    from curriculum.formatting import format_python

    client = TestClient(app.app)
    code = "def solve(x): return x+1"
    assert client.post("/api/format", json={"code": code}).json() == {
        "code": "def solve(x):\n    return x + 1\n"
    }
    assert client.post("/api/format", json={"code": "if"}).json() == {"code": None}
    for unit in app.course:
        for key in ("base", "variant"):
            problem = unit[key]
            assert format_python(problem["code"]) == problem["code"]
            calls = "\n".join(problem["calls"]) + "\n"
            assert format_python(calls) == calls
            lines = problem["code"].splitlines()
            assert all(lines[f["line"] - 1].strip() for f in problem["frames"])
