"""Import/export complete concepts without touching learner history."""

import argparse
import json
import sqlite3
from pathlib import Path
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    StringConstraints,
    TypeAdapter,
)

from curriculum.build import compile_problem
from curriculum.store import DATABASE, PROBLEMS, load_course, save_course

Text = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]
Number = Annotated[int, Field(ge=0, le=9007199254740991)]


class Content(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Explanation(Content):
    title: Text
    instructions: Text
    example: Text


class Case(Content):
    code: Text
    answer: JsonValue


class Checkpoint(Content):
    question: Text
    hint: Text
    why: Text
    cases: list[Case] = Field(min_length=1)


class Problem(Content):
    prompt: Text
    code: Text
    inputs: list[JsonValue] = Field(min_length=3)
    exampleNotes: list[Text] = Field(min_length=3, max_length=3)


class Concept(Content):
    id: Number
    position: Number
    phase: Text
    phaseOrder: Number
    prerequisite: Number | None
    title: Text = Field(max_length=100)
    lesson: Text
    cost: Text
    explain: Explanation
    checkpoint: Checkpoint
    recognition: Text
    base: Problem
    variant: Problem


def export_units(course):
    for unit in course:
        data = unit.copy()
        for name in PROBLEMS.values():
            task = unit[name]
            data[name] = {
                "prompt": task["prompt"],
                "code": task["code"],
                "exampleNotes": task["exampleNotes"],
                "inputs": [x for x, _ in task["tests"]],
            }
        yield data


def compile_units(source):
    concepts = TypeAdapter(list[Concept]).validate_json(source)
    if not concepts:
        raise ValueError("Expected at least one concept")
    for concept in concepts:
        unit = concept.model_dump()
        for name in PROBLEMS.values():
            unit[name] = compile_problem(unit["title"], unit[name])
        yield unit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DATABASE)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("dump", help="Print the API course JSON")
    export = commands.add_parser("export", help="Write editable JSON")
    export.add_argument("file", type=Path)
    export.add_argument("--id", type=int)
    ingest = commands.add_parser(
        "import", help="Compile trusted Python solutions and add concepts"
    )
    ingest.add_argument("file", type=Path)
    ingest.add_argument(
        "--trusted",
        required=True,
        action="store_true",
        help="Allow local execution of reference Python code",
    )
    ingest.add_argument(
        "--update", action="store_true", help="Allow editing existing IDs"
    )
    args = parser.parse_args()
    try:
        if args.command == "import":
            units = list(compile_units(args.file.read_bytes()))
            save_course(units, args.db, update=args.update)
            print(f"Saved {len(units)} concepts in {args.db}")
        elif args.command == "dump":
            print(json.dumps(load_course(args.db)))
        else:
            course = load_course(args.db)
            selected = [u for u in course if args.id is None or u["id"] == args.id]
            if not selected:
                parser.error("Unknown concept ID")
            with args.file.open("x", encoding="utf-8") as output:
                json.dump(
                    list(export_units(selected)), output, indent=2, ensure_ascii=False
                )
                output.write("\n")
    except (ValueError, TypeError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
