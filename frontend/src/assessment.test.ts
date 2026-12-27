// @vitest-environment jsdom
import { render, fireEvent, screen, cleanup } from "@testing-library/svelte";
import { it, expect, vi, afterEach } from "vitest";
import Feedback from "./Feedback.svelte";
import App from "./App.svelte";
import course from "../test-course.mjs";

afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
});
async function click(name: RegExp) {
  await fireEvent.click(await screen.findByRole("button", { name }));
}
async function setup(fail = false) {
  const requests: any[] = [];
  vi.stubGlobal("scrollTo", () => {});
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url, opts) => {
      if (url === "/api/assessment") {
        const data = JSON.parse(opts.body);
        requests.push(data);
        if (fail)
          return { ok: false, json: async () => ({ detail: "No usage left" }) };
        return {
          ok: true,
          json: async () => ({
            ...data,
            result: data.assisted ? "help" : "pass",
            assessment: {
              model: data.model,
              score: 9,
              correctness: 4,
              reasoning: 3,
              complexity: 2,
              limitations: 0,
              strength: "Explained the invariant.",
              improvement: "Consider empty inputs.",
              follow_up: "What about negative numbers?",
              weakness: "edge cases",
            },
          }),
        };
      }
      return {
        ok: true,
        json: async () => (url === "/api/course" ? course : { events: [] }),
      };
    }),
  );
  render(App);
  await click(/Start session/);
  await click(/Test my recall/);
  await fireEvent.input(screen.getByRole("textbox"), {
    target: { value: "Track the largest value of the prefix." },
  });
  return requests;
}
it("sends only on click, permits a supported revision before revealing the reference", async () => {
  const requests = await setup();
  screen.getByText(course[0].explain.instructions);
  screen.getByText(course[0].explain.example);
  expect(screen.queryByText(course[0].base.exampleNotes[0])).toBeNull();
  expect(document.querySelector(".test-examples")).toBeNull();
  expect(requests).toHaveLength(0);
  await click(/Grade with GPT/);
  await screen.findByText("Explained the invariant.");
  expect(requests[0].model).toBe("gpt-6-luna");
  expect(screen.queryByText(course[0].lesson)).toBeNull();
  await click(/Revise answer/);
  expect((screen.getByRole("textbox") as HTMLTextAreaElement).value).toBe(
    requests[0].answer,
  );
  await click(/Grade with GPT/);
  await screen.findByText("Completed with support");
  expect(requests[1].assisted).toBe(true);
  await click(/Show reference explanation/);
  await screen.findByText(course[0].lesson);
  await click(/Progress/);
  await screen.findByText(/edge cases · 2 assessments/);
});
it("keeps manual grading available after an unavailable review", async () => {
  const requests = await setup(true);
  await click(/Grade with GPT/);
  await screen.findByText("No usage left");
  expect((screen.getByRole("textbox") as HTMLTextAreaElement).value).toBe(
    requests[0].answer,
  );
  await click(/Check myself/);
  await click(/Yes, all three/);
  await screen.findByText("Passed independently");
  expect(requests).toHaveLength(1);
});
it("requires an explicit modified shortcut for GPT and ignores repeats", async () => {
  const requests = await setup();
  const answer = screen.getByRole("textbox");
  const keys = { key: "Enter", ctrlKey: true, shiftKey: true };
  await fireEvent.keyDown(answer, { ...keys, repeat: true });
  expect(requests).toHaveLength(0);
  await fireEvent.keyDown(answer, keys);
  await screen.findByText("Explained the invariant.");
  expect(requests).toHaveLength(1);
});

it("shows code behavior and costs without a second grade or forced advice", () => {
  const review = {
    model: "gpt-6-luna",
    behavior: "The base case covers both zero and one.",
    efficiency: "The recursive calls use O(n) stack space.",
    improvement: "",
    weakness: "none",
  };
  render(Feedback, { review, advisory: true });
  screen.getByText(review.behavior);
  screen.getByText(review.efficiency);
  expect(
    screen.queryByText(/Suggested change|Try explaining|Reasoning|10 ·/),
  ).toBeNull();
});

it("offers optional feedback after self-grading and hides the submission on a fresh review", async () => {
  const requests = await setup();
  await click(/Check myself/);
  await click(/Yes, all three/);
  await screen.findByText("Passed independently");
  expect(requests).toHaveLength(0);
  await click(/Grade with GPT/);
  await screen.findByText("Explained the invariant.");
  expect(requests[0].feedback_only).toBe(true);
  expect(requests[0].answer).toBe("Track the largest value of the prefix.");
  await click(/Progress/);
  expect(document.querySelectorAll("main details")).toHaveLength(1);
  await click(/Try again/);
  expect((screen.getByRole("textbox") as HTMLTextAreaElement).value).toBe("");
  await click(/Reveal answer/);
  screen.getByText(requests[0].answer);
});

it("allows analysis from history without creating an extra submission", async () => {
  const requests = await setup();
  await click(/Check myself/);
  await click(/Needs review/);
  await screen.findByText("Keep practising");
  await click(/Progress/);
  await fireEvent.click(screen.getByText("Get feedback"));
  await fireEvent.click(screen.getByText("Grade with GPT"));
  await screen.findByText("Explained the invariant.");
  expect(requests).toHaveLength(1);
  expect(requests[0].feedback_only).toBe(true);
  expect(document.querySelectorAll("main details")).toHaveLength(1);
  expect(document.querySelector("main details summary")?.textContent).toContain(
    "miss",
  );
});
