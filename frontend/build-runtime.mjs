import { copyFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";

const output = join("dist", "runtime");
mkdirSync(output, { recursive: true });
const assets = {
  runtime: ["frame.html", "frame.js", "runner.js", "grade.py"],
  "node_modules/pyodide": [
    "pyodide.js",
    "pyodide.asm.js",
    "pyodide.asm.wasm",
    "python_stdlib.zip",
    "pyodide-lock.json",
  ],
};
for (const [folder, files] of Object.entries(assets)) {
  for (const file of files) {
    copyFileSync(join(folder, file), join(output, file));
  }
}
