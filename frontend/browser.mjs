// Executed by uv so "python" resolves to the project's interpreter on all platforms.
import { chromium } from "playwright";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import assert from "node:assert/strict";

const temp = await mkdtemp(join(tmpdir(), "DSA Coach "));
const child = spawn("python", ["run.py"], {
  env: { ...process.env, COACH_DB: join(temp, "smoke.sqlite") },
  stdio: ["ignore", "pipe", "inherit"],
});
const exit = once(child, "exit");
let browser;
try {
  // The launcher announces the URL only after reserving both ports.
  // Never drive a learner's existing server if this one failed to bind.
  const [output] = await Promise.race([
    once(child.stdout, "data"),
    exit.then(() => {
      throw new Error("DSA Coach failed to start");
    }),
  ]);
  assert.match(output.toString(), /http:\/\/127\.0\.0\.1:8765/);
  browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  page.setDefaultTimeout(15000);
  page.on("pageerror", console.error);
  await page.goto("http://127.0.0.1:8765/");
  const events = async () =>
    (await (await page.request.get("http://127.0.0.1:8765/api/history")).json())
      .events;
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
  await click("Continue →");
  const course = await (
    await page.request.get("http://127.0.0.1:8765/api/course")
  ).json();
  await page.locator(".cm-content").focus();
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.insertText(course[0].base.code);
  await click("Run tests");
  await page.getByText(/All tests passed/).waitFor({ timeout: 40000 });
  assert.equal((await events()).length, 2);
  await click("Submit & continue");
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
