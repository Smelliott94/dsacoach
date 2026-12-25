"""Local attempt storage. Each operation owns its connection and transaction."""

import json
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path


class HistoryStore:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connection(self):
        self.path.parent.mkdir(exist_ok=True, parents=True)
        with closing(sqlite3.connect(self.path)) as con, con:
            con.execute("CREATE TABLE IF NOT EXISTS history (event TEXT NOT NULL)")
            yield con

    def read(self):
        with self.connection() as con:
            rows = con.execute("SELECT event FROM history ORDER BY rowid")
            return [json.loads(row[0]) for row in rows]

    def append(self, event: str):
        with self.connection() as con:
            con.execute("INSERT INTO history VALUES (?)", (event,))

    def replace(self, events):
        with self.connection() as con:
            con.execute("DELETE FROM history")
            con.executemany("INSERT INTO history VALUES (?)", ((e,) for e in events))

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
