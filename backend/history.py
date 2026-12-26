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
            con.execute("CREATE TABLE IF NOT EXISTS known (unit INTEGER PRIMARY KEY)")
            yield con

    def read(self):
        return self.snapshot()[0]

    def snapshot(self):
        with self.connection() as con:
            con.execute("BEGIN")
            rows = con.execute("SELECT event FROM history ORDER BY rowid")
            events = [json.loads(row[0]) for row in rows]
            known = [r[0] for r in con.execute("SELECT unit FROM known ORDER BY unit")]
            return events, known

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
            con.execute("DELETE FROM history")
            con.executemany("INSERT INTO history VALUES (?)", ((e,) for e in events))
            con.execute("DELETE FROM known")
            con.executemany("INSERT INTO known VALUES (?)", ((i,) for i in known))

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
