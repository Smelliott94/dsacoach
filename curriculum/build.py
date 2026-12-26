"""Generate expected outputs and walkthroughs for trusted author input."""

import copy
import sys

from curriculum.formatting import format_python


def compile_problem(title, task):
    cases = task["inputs"]
    code = format_python(task["code"])
    if not code:
        raise ValueError(f"Invalid reference solution for {title}")
    calls = format_python("".join(f"solve({x!r})\n" for x in cases)).splitlines()
    if len(calls) != len(cases):
        raise ValueError(f"Example call wraps for {title}")
    space = {}
    exec(code, space)  # noqa: S102 - explicitly trusted author input only

    if not callable(space.get("solve")):
        raise TypeError(f"Missing solve(x) for {title}")
    tests = [[x, space["solve"](copy.deepcopy(x))] for x in cases]
    frames = []

    def trace(frame, event, arg):
        if (
            frame.f_code.co_filename == "<string>"
            and event in ("line", "return")
            and len(frames) < 2000
        ):
            state = {
                k: repr(v)[:100]
                for k, v in frame.f_locals.items()
                if isinstance(v, (list, str, int, float, set, dict, type(None)))
            }
            if event == "return":
                state["return"] = repr(arg)
            cells = {
                k: [str(i) for i in v]
                for k, v in frame.f_locals.items()
                if isinstance(v, (str, list))
                and 0 < len(v) <= 12
                and all(isinstance(i, (int, str, type(None))) for i in v)
            }
            frames.append({"line": frame.f_lineno, "state": state, "cells": cells})
        return trace

    previous = sys.gettrace()
    sys.settrace(trace)
    try:
        space["solve"](copy.deepcopy(cases[0]))
    finally:
        sys.settrace(previous)
    if not frames or "return" not in frames[-1]["state"]:
        raise ValueError(f"Missing or truncated walkthrough for {title}")
    return {
        "prompt": task["prompt"],
        "exampleNotes": task["exampleNotes"],
        "code": code,
        "tests": tests,
        "frames": frames,
        "calls": calls,
    }
