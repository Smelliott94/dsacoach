// Executed by uv so "python" resolves to the project's interpreter on all platforms.
import { chromium } from "playwright";
import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { once } from "node:events";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { existsSync } from "node:fs";
import { join, resolve } from "node:path";
import assert from "node:assert/strict";

const temp = await mkdtemp(join(tmpdir(), "DSA Coach "));
const child = spawn("python", ["run.py"], {
  env: {
    ...process.env,
    COACH_EPHEMERAL_PORTS: "1",
    COACH_DB: join(temp, "smoke.sqlite"),
  },
  stdio: ["ignore", "pipe", "inherit"],
});
const exit = once(child, "exit");
let browser;
try {
  // The launcher announces the URL only after reserving both ports.
  // Never drive a learner's existing server if this one failed to bind.
  const [output] = await Promise.race([
    once(createInterface({ input: child.stdout }), "line"),
    exit.then(() => {
      throw new Error("DSA Coach failed to start");
    }),
  ]);
  const origin = output.match(
    /^DSA Coach - open (http:\/\/127\.0\.0\.1:\d+)\//,
  )?.[1];
  assert.ok(origin, output);
  // Linux hosts without sudo can unpack missing shared libraries locally.
  const libs = resolve(".tools/chromium-libs");
  const env = { ...process.env };
  if (process.platform === "linux" && existsSync(libs))
    env.LD_LIBRARY_PATH = [env.LD_LIBRARY_PATH, libs].filter(Boolean).join(":");
  browser = await chromium.launch({ headless: true, env });
  const page = await browser.newPage();
  page.setDefaultTimeout(15000);
  page.on("pageerror", console.error);
  await page.goto(origin);
  const events = async () =>
    (await (await page.request.get(origin + "/api/history")).json()).events;
  const click = (name) => page.getByRole("button", { name }).first().click();
  await click("Start session");
  await click("Step →");
  await click("Test my recall");
  await page.locator("textarea").fill("Keep a running maximum in one pass.");
  await click("Check myself");
  await click("Yes, all three");
  await click("Continue →");
  await page.locator("textarea").fill("7");
  await click("Check answer");
  const runners = () =>
    page.workers().filter((w) => w.url().endsWith("/runner.js"));
  assert.equal(runners().length, 0);
  const first = page.waitForEvent("worker", (w) =>
    w.url().endsWith("/runner.js"),
  );
  await click("Continue →");
  const course = await (await page.request.get(origin + "/api/course")).json();
  await page.locator(".cm-content").focus();
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.insertText(course[0].base.code);
  const worker = await first;
  assert.equal(runners().length, 1);
  const replacement = page.waitForEvent("worker", (w) =>
    w.url().endsWith("/runner.js"),
  );
  await click("Run tests");
  await page.getByText(/All tests passed/).waitFor({ timeout: 40000 });
  assert.equal((await events()).length, 2);
  const next = await replacement;
  assert.notEqual(worker, next);
  assert.equal(runners().length, 1);
  const stopped = next.waitForEvent("close", { timeout: 10000 });
  await click("Submit & continue");
  await stopped;
  assert.equal(runners().length, 0);
  await page.getByRole("heading", { name: "Recognition" }).waitFor();
  assert.equal((await events()).length, 3);
  await click("Challenge");
  await page.getByText(/MIXED PATTERNS/).waitFor();
  console.log("Browser flow passed");
} finally {
  child.kill();
  await browser?.close();
  await exit;
  await rm(temp, { recursive: true, force: true });
}
