"""Executed by Pyodide in a disposable browser worker, never on the server."""

import contextlib
import io
import json
import traceback


class Output(io.StringIO):
    def write(self, s):
        if self.tell() + len(s) > 4000:
            raise ValueError("Output exceeded 4000 characters")
        return super().write(s)


def grade(submission):
    p = json.loads(submission)
    out = Output()
    rows = []
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            solution = compile(p["code"], "solution.py", "exec")
            for arg, expected in p["tests"]:
                original = repr(arg)
                env = {}
                exec(solution, env)
                actual = env["solve"](arg)
                equal = json.loads(json.dumps(actual)) == expected and type(
                    actual
                ) is type(expected)
                rows.append(
                    dict(
                        input=original,
                        got=repr(actual)[:400],
                        want=repr(expected),
                        ok=equal,
                    )
                )
        return dict(rows=rows, output=out.getvalue())
    except BaseException:
        return dict(error=traceback.format_exc(limit=-3)[-1200:], output=out.getvalue())


json.dumps(grade(globals()["payload"]))
