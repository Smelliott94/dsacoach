// Test the same SQLite projection the API serves, without a checked-in fixture.
import { execFileSync } from "node:child_process";

const course = JSON.parse(
  execFileSync(
    "uv",
    ["run", "--offline", "--no-sync", "python", "-m", "curriculum", "dump"],
    {
      cwd: "..",
      encoding: "utf8",
      maxBuffer: 16 * 1024 * 1024,
    },
  ),
);

// UI tests use the original lessons as fixtures even after roadmap insertions.
export default course.sort((a, b) => a.id - b.id);
