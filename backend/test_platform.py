import errno
from contextlib import ExitStack
from unittest.mock import MagicMock

import pytest

import run
from backend import assessment, runtime
from backend.history import HistoryStore


def test_missing_build_reports_setup(tmp_path, monkeypatch):
    monkeypatch.setattr(runtime, "DIST", tmp_path)
    with pytest.raises(SystemExit, match="npm run setup"):
        runtime.check_build()


@pytest.mark.parametrize(
    ("error", "hint"),
    [(errno.EADDRINUSE, "free this port"), (errno.EPERM, "permission")],
)
def test_bind_failure_releases_both_sockets(monkeypatch, error, hint):
    first, second = MagicMock(), MagicMock()
    first.__enter__.return_value = first
    second.__enter__.return_value = second
    second.bind.side_effect = OSError(error, "bind failed")
    monkeypatch.setattr(run.socket, "socket", MagicMock(side_effect=[first, second]))
    with pytest.raises(SystemExit, match=hint), ExitStack() as stack:
        run.bind(stack, 8765)
        run.bind(stack, 8766)
    first.__exit__.assert_called_once()
    second.__exit__.assert_called_once()


def test_cross_platform_cli_environment(monkeypatch):
    monkeypatch.setenv("USERPROFILE", r"C:\Users\DSA Student")
    monkeypatch.setenv("SYSTEMROOT", r"C:\Windows")
    monkeypatch.setenv("OPENAI_API_KEY", "secret")
    monkeypatch.setenv("XDG_CONFIG_HOME", "/home/student/.config")
    env = assessment.environment()
    assert "USERPROFILE" in env and "SYSTEMROOT" in env and "XDG_CONFIG_HOME" in env
    assert "OPENAI_API_KEY" not in env


def test_history_unicode_and_stale_update(tmp_path):
    history = HistoryStore(tmp_path / "Leçons 📚" / "personal_progress.sqllite")
    original = '{"unit":0,"step":0,"time":1,"result":"pass","answer":"≤ 3"}'
    history.append(original)
    previous = history.find(1, 0, 0)
    events, _ = history.snapshot()
    assert events[0]["answer"] == "≤ 3"
    history.replace([original.replace("≤ 3", "≤ 4")])
    assert not history.update(previous, original)
    events, _ = history.snapshot()
    assert events[0]["answer"] == "≤ 4"
