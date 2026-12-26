"""SQLite curriculum. Only the authoring command writes to this database."""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

DATABASE = Path(__file__).with_name("course.sqlite")
INSTALLED = DATABASE.with_name("installed.sqlite")
PROBLEMS = {2: "base", 4: "variant"}


def load_course(path=None):
    if path is None:
        path = INSTALLED if INSTALLED.is_file() else DATABASE
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        return read_units(db)


def read_units(db):
    rows = db.execute("""
        SELECT c.id, c.title, p.name, p.position, c.position, c.prerequisite, l.body, l.cost
        FROM concepts c JOIN phases p ON c.phase_id=p.id JOIN lessons l ON l.concept_id=c.id
        ORDER BY p.position, p.id, c.position, c.id
    """)
    units = {
        key: {
            "id": key,
            "title": title,
            "phase": phase,
            "phaseOrder": phase_order,
            "position": position,
            "prerequisite": prep,
            "lesson": body,
            "cost": cost,
        }
        for key, title, phase, phase_order, position, prep, body, cost in rows
    }
    for key, step, prompt, details in db.execute("SELECT * FROM exercises"):
        unit = units[key]
        if step == 0:
            unit["explain"] = dict(title=prompt, **json.loads(details))
        elif step == 1:
            unit["checkpoint"] = dict(question=prompt, cases=[], **json.loads(details))
        elif step == 3:
            unit["recognition"] = prompt
        else:
            unit[PROBLEMS[step]] = {
                "prompt": prompt,
                "tests": [],
                "calls": [],
                "exampleNotes": [],
            }
    for key, _, code, answer in db.execute(
        "SELECT * FROM checkpoints ORDER BY concept_id, position"
    ):
        units[key]["checkpoint"]["cases"].append(
            {"code": code, "answer": json.loads(answer)}
        )
    for key, step, code, frames in db.execute("SELECT * FROM solutions"):
        units[key][PROBLEMS[step]].update(code=code, frames=json.loads(frames))
    for key, step, value, expected, call, note in db.execute("""
        SELECT concept_id, step, input, expected, call, note FROM test_cases
        LEFT JOIN examples USING (concept_id, step, position)
        ORDER BY concept_id, step, position
    """):
        task = units[key][PROBLEMS[step]]
        task["tests"].append([json.loads(value), json.loads(expected)])
        task["calls"].append(call)
        if note is not None:
            task["exampleNotes"].append(note)
    return list(units.values())


def write_unit(db, unit):
    key = unit["id"]
    phase_id = db.execute(
        """
        INSERT INTO phases(name, position) VALUES (?,?)
        ON CONFLICT(name) DO UPDATE SET position=excluded.position RETURNING id
    """,
        (unit["phase"], unit["phaseOrder"]),
    ).fetchone()[0]
    db.execute(
        """
        INSERT INTO concepts VALUES (?,?,?,?,?)
        ON CONFLICT(id) DO UPDATE SET phase_id=excluded.phase_id, position=excluded.position,
        title=excluded.title, prerequisite=excluded.prerequisite
    """,
        (key, phase_id, unit["position"], unit["title"], unit["prerequisite"]),
    )
    db.execute(
        "INSERT OR REPLACE INTO lessons VALUES (?,?,?)",
        (key, unit["lesson"], unit["cost"]),
    )
    db.execute("DELETE FROM exercises WHERE concept_id=?", (key,))
    db.execute("DELETE FROM checkpoints WHERE concept_id=?", (key,))

    def exercise(step, prompt, **details):
        db.execute(
            "INSERT INTO exercises VALUES (?,?,?,?)",
            (key, step, prompt, json.dumps(details)),
        )

    explanation = unit["explain"]
    exercise(
        0,
        explanation["title"],
        instructions=explanation["instructions"],
        example=explanation["example"],
    )
    checkpoint = unit["checkpoint"]
    exercise(1, checkpoint["question"], hint=checkpoint["hint"], why=checkpoint["why"])
    for i, case in enumerate(checkpoint["cases"]):
        db.execute(
            "INSERT INTO checkpoints VALUES (?,?,?,?)",
            (key, i, case["code"], json.dumps(case["answer"])),
        )
    exercise(3, unit["recognition"])
    for step, name in PROBLEMS.items():
        task = unit[name]
        exercise(step, task["prompt"])
        db.execute(
            "INSERT INTO solutions VALUES (?,?,?,?)",
            (key, step, task["code"], json.dumps(task["frames"])),
        )
        for i, ((value, expected), call) in enumerate(
            zip(task["tests"], task["calls"], strict=True)
        ):
            db.execute(
                "INSERT INTO test_cases VALUES (?,?,?,?,?,?)",
                (key, step, i, json.dumps(value), json.dumps(expected), call),
            )
        for i, note in enumerate(task["exampleNotes"]):
            db.execute("INSERT INTO examples VALUES (?,?,?,?)", (key, step, i, note))


def save_course(units, path=DATABASE, *, update=False):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(
            Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        )
        db.execute("BEGIN IMMEDIATE")
        existing = {row[0] for row in db.execute("SELECT id FROM concepts")}
        seen = set()
        phases = {}
        for unit in units:
            key = unit["id"]
            if key in seen or (key in existing and not update):
                raise ValueError(
                    f"Duplicate concept ID {key}. Use --update to edit an existing concept."
                )
            seen.add(key)
            if (
                phases.setdefault(unit["phase"], unit["phaseOrder"])
                != unit["phaseOrder"]
            ):
                raise ValueError(f"Conflicting phase order for {unit['phase']}")
            write_unit(db, unit)
        prerequisites = dict(db.execute("SELECT id, prerequisite FROM concepts"))
        for concept, key in prerequisites.items():
            chain = {concept}
            while key is not None:
                if key in chain or key not in prerequisites:
                    raise ValueError(f"Missing or cyclic prerequisite at {key}")
                chain.add(key)
                key = prerequisites[key]
