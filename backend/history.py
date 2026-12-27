"""Progress storage. Each operation owns its connection and transaction."""

import json
import os
import re
import sqlite3
from contextlib import closing, contextmanager
from itertools import batched
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit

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


def read_study(con):
    return dict(con.execute("SELECT id, data FROM study ORDER BY id"))


def insert_study(con, records):
    for key, value in records.items():
        con.execute("INSERT INTO study VALUES (?, ?)", (key, value))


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
                con.execute(
                    "CREATE TABLE IF NOT EXISTS study (id TEXT PRIMARY KEY, data TEXT NOT NULL)"
                )
                self._initialized = True
            yield con

    def details(self):
        """Probe the configured store without including credentials or learner data."""
        host = urlsplit(self.url).hostname if self.url else None
        result = {
            "engine": "Turso" if host else "SQLite",
            "database": host.removesuffix(".turso.io") if host else self.path.name,
            "host": host,
        }
        started = perf_counter()
        try:
            with self.connection() as con:
                counts = con.execute(
                    "SELECT (SELECT count(*) FROM history),"
                    " (SELECT count(*) FROM study), (SELECT count(*) FROM known)"
                ).fetchone()
        except (turso_serverless.Error, sqlite3.Error, OSError):
            return {**result, "connected": False}
        return {
            **result,
            "connected": True,
            "latencyMs": round((perf_counter() - started) * 1000),
            "events": counts[0],
            "study": counts[1],
            "known": counts[2],
        }

    def save_study(self, key, data):
        with self.connection() as con:
            con.execute("INSERT OR REPLACE INTO study VALUES (?,?)", (key, data))

    def snapshot(self, include_study=False):
        with self.connection() as con:
            con.execute("BEGIN")
            events, known = read_progress(con)
            result = ([json.loads(event) for event in events], known)
            if include_study:
                return *result, [json.loads(v) for v in read_study(con).values()]
            return result

    def upload(self):
        if not self.url:
            raise ValueError("Configure Turso and unset COACH_DB before uploading.")
        with closing(
            sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)
        ) as local:
            local.execute("BEGIN")
            events, known = read_progress(local)
            records = (
                read_study(local)
                if local.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='study'"
                ).fetchone()
                else {}
            )
        if not events and not known and not records:
            raise ValueError("There is no local progress to upload.")
        for event in events:
            json.loads(event)
        with self.connection() as con:
            con.execute("BEGIN IMMEDIATE")
            if con.execute(
                "SELECT EXISTS(SELECT 1 FROM history) OR EXISTS(SELECT 1 FROM known) OR EXISTS(SELECT 1 FROM study)"
            ).fetchone()[0]:
                raise ValueError(
                    "Turso already contains progress. Nothing was replaced."
                )
            insert_progress(con, events, known)
            insert_study(con, records)
            if read_progress(con) != (events, known) or read_study(con) != records:
                raise ValueError("Upload verification failed. Rolled back changes.")
        return len(events), len(known)

    def set_known(self, unit: int, known: bool):
        with self.connection() as con:
            if known:
                con.execute("INSERT OR IGNORE INTO known VALUES (?)", (unit,))
            else:
                con.execute("DELETE FROM known WHERE unit=?", (unit,))

    def append(self, event: str, review_id=None):
        with self.connection() as con:
            if review_id:
                con.execute("BEGIN IMMEDIATE")
                if con.execute(
                    "SELECT 1 FROM history WHERE json_extract(event,'$.reviewId')=?",
                    (review_id,),
                ).fetchone():
                    return
            con.execute("INSERT INTO history VALUES (?)", (event,))

    def replace(self, events, known=(), records=None):
        with self.connection() as con:
            con.execute("BEGIN IMMEDIATE")
            con.execute("DELETE FROM history")
            con.execute("DELETE FROM known")
            con.execute("DELETE FROM study")
            insert_study(con, records or {})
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
