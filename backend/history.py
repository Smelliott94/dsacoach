"""Progress storage. Each operation owns its connection and transaction."""

import json
import os
import re
import sqlite3
from contextlib import closing, contextmanager
from itertools import batched
from pathlib import Path

import turso_serverless
from dotenv import dotenv_values


def read_progress(con):
    rows = con.execute("SELECT event FROM history ORDER BY rowid")
    events = [row[0] for row in rows]
    known = [r[0] for r in con.execute("SELECT unit FROM known ORDER BY unit")]
    return events, known


def insert_progress(con, events, known):
    # Batch inserts so a restore doesn't need one HTTP request per attempt.
    for sql, values in (
        ("INSERT INTO history (event) VALUES ", events),
        ("INSERT INTO known (unit) VALUES ", known),
    ):
        for batch in batched(values, 100):
            con.execute(sql + ",".join(["(?)"] * len(batch)), batch)


class HistoryStore:
    def __init__(self, path: Path, *, url=None, token=None):
        self.path = path
        self.url = url
        self._token = token
        self._initialized = False

    @classmethod
    def configured(cls, root: Path):
        # Explicit local paths also isolate browser tests from cloud credentials.
        if path := os.getenv("COACH_DB"):
            return cls(Path(path))
        settings = dotenv_values(root / ".env", interpolate=False)
        url = os.getenv("TURSO_DATABASE_URL", settings.get("TURSO_DATABASE_URL"))
        token = os.getenv("TURSO_AUTH_TOKEN", settings.get("TURSO_AUTH_TOKEN"))
        path = root / "personal_progress.sqlite"
        if not url and not token:
            return cls(path)
        if not url or not token:
            raise ValueError("Set both TURSO_DATABASE_URL and TURSO_AUTH_TOKEN.")
        if not re.fullmatch(r"(?:turso|https|libsql)://[\w.-]+\.turso\.io/?", url):
            raise ValueError("Use the database URL from Turso Cloud.")
        return cls(path, url=url, token=token)

    @contextmanager
    def connection(self):
        if self.url:
            db = turso_serverless.connect(
                self.url, auth_token=self._token, isolation_level=None
            )
        else:
            self.path.parent.mkdir(exist_ok=True, parents=True)
            db = sqlite3.connect(self.path)
        with closing(db) as con, con:
            if not self._initialized:
                con.execute("CREATE TABLE IF NOT EXISTS history (event TEXT NOT NULL)")
                con.execute(
                    "CREATE TABLE IF NOT EXISTS known (unit INTEGER PRIMARY KEY)"
                )
                self._initialized = True
            yield con

    def snapshot(self):
        with self.connection() as con:
            con.execute("BEGIN")
            events, known = read_progress(con)
            return [json.loads(event) for event in events], known

    def upload(self):
        if not self.url:
            raise ValueError("Configure Turso and unset COACH_DB before uploading.")
        with closing(
            sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)
        ) as local:
            local.execute("BEGIN")
            events, known = read_progress(local)
        if not events and not known:
            raise ValueError("There is no local progress to upload.")
        for event in events:
            json.loads(event)
        with self.connection() as con:
            con.execute("BEGIN IMMEDIATE")
            if con.execute(
                "SELECT EXISTS(SELECT 1 FROM history) OR EXISTS(SELECT 1 FROM known)"
            ).fetchone()[0]:
                raise ValueError(
                    "Turso already contains progress. Nothing was replaced."
                )
            insert_progress(con, events, known)
            if read_progress(con) != (events, known):
                raise ValueError("Upload verification failed. Rolled back changes.")
        return len(events), len(known)

    def set_known(self, unit: int, known: bool):
        with self.connection() as con:
            if known:
                con.execute("INSERT OR IGNORE INTO known VALUES (?)", (unit,))
            else:
                con.execute("DELETE FROM known WHERE unit=?", (unit,))

    def append(self, event: str):
        with self.connection() as con:
            con.execute("INSERT INTO history VALUES (?)", (event,))

    def replace(self, events, known=()):
        with self.connection() as con:
            con.execute("BEGIN IMMEDIATE")
            con.execute("DELETE FROM history")
            con.execute("DELETE FROM known")
            insert_progress(con, events, known)

    def find(self, time: int, unit: int, step: int):
        with self.connection() as con:
            return con.execute(
                """SELECT rowid,event FROM history
                WHERE json_extract(event,'$.time')=?
                  AND json_extract(event,'$.unit')=?
                  AND json_extract(event,'$.step')=?
                  AND json_extract(event,'$.result')!='note' LIMIT 1""",
                (time, unit, step),
            ).fetchone()

    def update(self, previous: tuple[int, str], event: str) -> bool:
        # A backup may have been restored while an optional review was running.
        with self.connection() as con:
            changed = con.execute(
                "UPDATE history SET event=? WHERE rowid=? AND event=?",
                (event, *previous),
            )
            return changed.rowcount == 1


if __name__ == "__main__":
    try:
        store = HistoryStore.configured(Path(__file__).resolve().parents[1])
        attempts, concepts = store.upload()
    except turso_serverless.Error:
        raise SystemExit(
            "Could not confirm upload. Check Turso credentials and connectivity, then verify Progress."
        ) from None
    except (ValueError, sqlite3.Error) as exc:
        raise SystemExit(str(exc)) from None
    print(
        f"Uploaded {attempts} history entries and {concepts} known concepts to Turso."
    )
