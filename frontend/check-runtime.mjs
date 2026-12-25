import { resolve, sep } from "node:path";
import { createRequire } from "node:module";
globalThis.require = createRequire(import.meta.url);
globalThis.__dirname = resolve("dist", "runtime");
import { loadPyodide } from "pyodide";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
const py = await loadPyodide({ indexURL: globalThis.__dirname + sep });
const grade = readFileSync("dist/runtime/grade.py", "utf8");
function run(p) {
  py.globals.set("payload", JSON.stringify(p));
  return JSON.parse(py.runPython(grade));
}
const course = JSON.parse(readFileSync("../curriculum/course.json", "utf8"));
let count = 0;
for (const u of course)
  for (const problem of [u.base, u.variant]) {
    const r = run(problem);
    assert(
      r.rows?.every((x) => x.ok),
      u.title + JSON.stringify(r),
    );
    count += r.rows.length;
  }
assert(
  !run({ ...course[0].base, code: "def solve(x): return True" }).rows[0].ok,
);
assert(run({ ...course[0].base, code: "def" }).error);
assert(run({ ...course[0].base, code: 'print("a"*5000)' }).error);
console.log(
  count + " reference checks passed, including both problems per concept.",
);
