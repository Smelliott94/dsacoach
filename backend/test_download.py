import hashlib
import json
import sqlite3
import subprocess
from pathlib import Path

import pytest

from curriculum import download, store


def metadata(tag, data):
    return {
        "tag_name": tag,
        "prerelease": False,
        "draft": False,
        "assets": [
            {
                "name": "course.sqlite",
                "size": len(data),
                "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
            }
        ],
    }


def test_selects_latest_stable_curriculum_across_pages(monkeypatch):
    latest = metadata("curriculum-v1.10.0", b"")
    pages = [
        [metadata("v3.0.0", b""), metadata("curriculum-v1.9.0", b"")],
        [
            latest,
            {**metadata("curriculum-v2.0.0", b""), "draft": True},
            {**metadata("curriculum-v2.1.0", b""), "prerelease": True},
        ],
    ]
    monkeypatch.setattr(download, "gh", lambda *args: json.dumps(pages))
    assert download.release("latest") == latest
    with pytest.raises(ValueError, match="Expected"):
        download.release("../bad")


def test_pinned_install_and_revert(tmp_path, monkeypatch):
    bundled = store.load_course(store.DATABASE)
    source = tmp_path / "source.sqlite"
    concept = {**bundled[0], "prerequisite": None, "title": "New lesson"}
    store.save_course([concept], source)
    data = source.read_bytes()
    target = tmp_path / "installed.sqlite"
    monkeypatch.setattr(store, "INSTALLED", target)

    def cli(cmd, timeout):
        assert cmd[0] == "gh"
        if cmd[1] == "api":
            assert cmd[2].endswith("/tags/curriculum-v1.2.0")
            return json.dumps(metadata("curriculum-v1.2.0", data)).encode()
        assert cmd[1:4] == ["release", "download", "curriculum-v1.2.0"]
        assert cmd[cmd.index("--pattern") + 1] == "course.sqlite"
        Path(cmd[cmd.index("--output") + 1]).write_bytes(data)
        return b""

    monkeypatch.setattr(subprocess, "check_output", cli)
    download.install("1.2.0", target)
    assert store.load_course() == [concept]
    download.install("bundled", target)
    assert store.load_course() == bundled


@pytest.mark.parametrize("failure", ["checksum", "invalid", "missing", "interrupted"])
def test_failed_install_preserves_active_course(tmp_path, monkeypatch, failure):
    target = tmp_path / "installed.sqlite"
    target.write_bytes(b"previous")
    data = b"invalid database"
    item = metadata("curriculum-v1.0.0", data)
    if failure == "missing":
        item["assets"] = []
    monkeypatch.setattr(download, "release", lambda version: item)

    def cli(*args):
        Path(args[-1]).write_bytes(b"wrong" if failure == "checksum" else data)
        if failure == "interrupted":
            raise OSError("interrupted")

    monkeypatch.setattr(download, "gh", cli)
    with pytest.raises((OSError, ValueError, sqlite3.DatabaseError)):
        download.install("latest", target)
    assert target.read_bytes() == b"previous"
    assert list(tmp_path.iterdir()) == [target]
