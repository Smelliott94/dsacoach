"""Install a released course without modifying the bundled authoring database."""

import argparse
import hashlib
import json
import re
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import TypeAdapter

from curriculum.__main__ import Concept, export_units
from curriculum.store import INSTALLED, PROBLEMS, read_units

REPO = "Smelliott94/dsacoach"
RELEASES = f"repos/{REPO}/releases"
VERSION = r"([0-9]+)\.([0-9]+)\.([0-9]+)"


def gh(*args):
    try:
        return subprocess.check_output(["gh", *args], timeout=120)
    except FileNotFoundError:
        raise ValueError(
            "Install GitHub CLI from https://cli.github.com/ and run 'gh auth login'."
        ) from None
    except subprocess.CalledProcessError:
        raise ValueError(
            "Check the release tag and your access with 'gh auth status'."
        ) from None
    except subprocess.TimeoutExpired:
        raise ValueError("GitHub CLI timed out.") from None


def release(version):
    if version != "latest":
        version = version.removeprefix("curriculum-").removeprefix("v")
        if not re.fullmatch(VERSION, version):
            raise ValueError("Expected latest, bundled or a version like 1.2.0.")
        tag = f"curriculum-v{version}"
        item = json.loads(gh("api", f"{RELEASES}/tags/{tag}"))
        if item["tag_name"] != tag or item["draft"] or item["prerelease"]:
            raise ValueError(f"{tag} is not a published stable release.")
        return item

    # Application releases share this repository. Compare only curriculum tags.
    pages = json.loads(gh("api", f"{RELEASES}?per_page=100", "--paginate", "--slurp"))
    candidates = {}
    for page in pages:
        for item in page:
            match = re.fullmatch("curriculum-v" + VERSION, item["tag_name"])
            if match and not item["draft"] and not item["prerelease"]:
                candidates[tuple(map(int, match.groups()))] = item
    if not candidates:
        raise ValueError("No published curriculum releases found.")
    return candidates[max(candidates)]


def validate(path):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        if (
            db.execute("PRAGMA integrity_check").fetchone() != ("ok",)
            or db.execute("PRAGMA foreign_key_check").fetchone()
        ):
            raise ValueError("Curriculum failed SQLite integrity checks.")
        course = read_units(db)
        if (
            not course
            or len(course) != db.execute("SELECT count(*) FROM concepts").fetchone()[0]
        ):
            raise ValueError("Empty or incomplete curriculum.")
    # Validate the authored data without running downloaded Python solutions.
    TypeAdapter(list[Concept]).validate_python(list(export_units(course)))
    for unit in course:
        for name in PROBLEMS.values():
            if not unit[name]["frames"] or not all(unit[name]["calls"]):
                raise ValueError("Incomplete solution walkthrough.")
    return len(course)


def install(version, target=INSTALLED):
    if version == "bundled":
        target.unlink(missing_ok=True)
        return "Using the bundled curriculum."
    item = release(version)
    asset = next((a for a in item["assets"] if a["name"] == "course.sqlite"), None)
    if not asset:
        raise ValueError(f"{item['tag_name']} has no course.sqlite asset.")
    with TemporaryDirectory(dir=target.parent) as folder:
        staged = Path(folder) / "course.sqlite"
        gh(
            "release",
            "download",
            item["tag_name"],
            "--repo",
            REPO,
            "--pattern",
            "course.sqlite",
            "--output",
            str(staged),
        )
        with staged.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        if (
            staged.stat().st_size != asset["size"]
            or asset.get("digest") != "sha256:" + digest
        ):
            raise ValueError("Curriculum size or SHA-256 checksum mismatch.")
        count = validate(staged)
        staged.replace(target)
    return f"Installed {item['tag_name']} ({count} concepts)."


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "version",
        nargs="?",
        default="latest",
        help="latest (default), a version such as 1.2.0, or bundled",
    )
    args = parser.parse_args()
    try:
        print(install(args.version), "Restart DSA Coach to apply.")
    except (OSError, sqlite3.Error, KeyError, TypeError, ValueError) as exc:
        raise SystemExit(f"Could not install curriculum: {exc}") from None
