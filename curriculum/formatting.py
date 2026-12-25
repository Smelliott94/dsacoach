"""Consistent, offline Python formatting for lessons and the local editor."""

import subprocess
from pathlib import Path

from ruff import find_ruff_bin

CONFIG = Path(__file__).resolve().parents[1] / "pyproject.toml"


def format_python(source: str) -> str | None:
    """Return None for an incomplete or invalid draft. Never execute the input."""
    result = subprocess.run(
        [find_ruff_bin(), "format", "--config", str(CONFIG), "-"],
        input=source,
        encoding="utf-8",
        capture_output=True,
        check=False,
        timeout=5,
    )
    if result.returncode:
        if "Failed to parse" in result.stderr:
            return None
        result.check_returncode()
    return result.stdout
