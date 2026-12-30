import { createHash } from "node:crypto";
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { gzipSync } from "node:zlib";
import { join } from "node:path";

const output = join("dist", "runtime");
const files = [
  "runtime/runner.js",
  "runtime/grade.py",
  ...[
    "pyodide.js",
    "pyodide.asm.js",
    "pyodide.asm.wasm",
    "python_stdlib.zip",
    "pyodide-lock.json",
  ].map((file) => "node_modules/pyodide/" + file),
];
// All relative imports and fetches share the worker's content-addressed URL.
const hash = createHash("sha256");
const assets = files.map((path) => {
  const data = readFileSync(path);
  hash.update(path + ":" + data.length + ":").update(data);
  return [path.split("/").pop(), data];
});
const version = hash.digest("hex");
mkdirSync(join(output, version), { recursive: true });
for (const [file, data] of assets) {
  const path = join(output, version, file);
  writeFileSync(path, data);
  if (file.endsWith(".wasm")) writeFileSync(path + ".gz", gzipSync(data));
}
for (const file of ["frame.html", "frame.js"])
  copyFileSync(join("runtime", file), join(output, file));
writeFileSync(join(output, "version.txt"), version);
