// @vitest-environment jsdom
import { render, fireEvent, screen, cleanup } from "@testing-library/svelte";
import { beforeEach, afterEach, it, expect, vi } from "vitest";
import App from "./App.svelte";
import course from "../test-course.mjs";

beforeEach(() => {
  vi.stubGlobal("scrollTo", () => {});
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function click(name: RegExp) {
  await fireEvent.click(await screen.findByRole("button", { name }));
}

function renderCourse(
  lessons = course,
  events: object[] = [],
  storage?: "turso",
) {
  const requests = vi.fn(async (url: string) => ({
    ok: true,
    json: async () => (url === "/api/course" ? lessons : { events, storage }),
  }));
  vi.stubGlobal("fetch", requests);
  render(App);
  return requests;
}

it("identifies shared storage and warns before replacing shared progress", async () => {
  const confirm = vi.fn(() => false);
  vi.stubGlobal("confirm", confirm);
  const requests = renderCourse(course, [], "turso");
  await screen.findByText("Saved to Turso");
  await click(/^Progress/);
  await fireEvent.change(document.getElementById("file")!, {
    target: { files: [new File(["{}"], "backup.json")] },
  });
  expect(confirm).toHaveBeenCalledWith(
    expect.stringMatching(/shared history in Turso/),
  );
  expect(requests).toHaveBeenCalledTimes(3);
});

it("opens a lesson, records recall, then masks the challenge topic", async () => {
  renderCourse();
  await click(/Start session/);
  expect(document.querySelector(".trace-call")?.textContent).toContain(
    course[0].base.calls[0],
  );
  await click(/Step →/);
  await click(/Test my recall/);
  await fireEvent.input(screen.getByRole("textbox"), {
    target: { value: "Maintain the prefix maximum in linear time." },
  });
  await click(/Check myself/);
  await click(/Yes, all three/);
  await screen.findByText("Passed independently");
  await click(/^Continue →$/);
  await fireEvent.input(screen.getByRole("textbox"), {
    target: { value: "7" },
  });
  await click(/Check answer/);
  await screen.findByText("Passed independently");
  await click(/^Continue →$/);
  expect(document.querySelector(".cm-content")).toBeTruthy();
  await click(/Challenge/);
  expect(document.querySelector("small")?.textContent).toMatch(
    /MIXED PATTERNS/,
  );
  await click(/Progress/);
  await screen.findByText(/Understanding · 2/);
});

it("can pause the last concept and resume from Roadmap after reload", async () => {
  let known: number[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url, init) => {
      if (url === "/api/known") {
        const change = JSON.parse(init.body);
        known = change.known ? [change.unit] : [];
      }
      return {
        ok: true,
        json: async () =>
          url === "/api/course" ? course.slice(0, 1) : { events: [], known },
      };
    }),
  );
  const app = render(App);
  await click(/Mark as known/);
  await screen.findByText("All concepts marked as known");
  expect(known).toEqual([0]);
  app.unmount();
  render(App);
  await screen.findByText("All concepts marked as known");
  await click(/View roadmap/);
  await click(/Linear scan · Known/);
  await click(/Resume reviews/);
  await screen.findByText(/added back to practice/);
  await click(/^Today$/);
  await screen.findByRole("heading", { name: "Linear scan" });
  expect(known).toEqual([]);
});

it("resurfaces only this concept’s earlier notes after submitting a review", async () => {
  const events = [
    { unit: 0, step: 0, result: "pass", time: 1, answer: "Scan once." },
    {
      unit: 0,
      step: 0,
      result: "note",
      time: 2,
      answer: "Start with the first value.",
    },
    {
      unit: 0,
      step: 2,
      result: "note",
      time: 3,
      answer: "Consider all-negative lists.",
    },
    {
      unit: 1,
      step: 0,
      result: "note",
      time: 4,
      answer: "Remember the base case.",
    },
  ];
  renderCourse(course, events);
  await click(/Continue session/);
  expect(screen.queryByText(events[2].answer)).toBeNull();
  expect((screen.getByRole("textbox") as HTMLTextAreaElement).value).toBe("");
  expect(screen.queryByText(events[0].answer)).toBeNull();
  await click(/Reveal answer/);
  screen.getByText(events[0].answer);
  expect(screen.queryByText(events[2].answer)).toBeNull();
  await click(/^Again$/);
  await screen.findByText(events[2].answer);
  expect(screen.queryByText(events[3].answer)).toBeNull();
  const earlier = screen.getByText("Earlier notes (1)");
  expect(earlier.closest("details")?.open).toBe(false);
  await fireEvent.click(earlier);
  screen.getByText(events[1].answer);
  await fireEvent.input(
    screen.getByPlaceholderText("What would you remember next time?"),
    {
      target: { value: "New reminder" },
    },
  );
  await click(/Save note/);
  await screen.findByText("Journal entry saved.");
  expect(screen.queryByText("New reminder", { selector: "p" })).toBeNull();
  await click(/Retry with support/);
  expect(screen.queryByText(events[2].answer)).toBeNull();
  expect(screen.queryByText("New reminder")).toBeNull();
});

it("navigates in display order and saves the stable concept ID", async () => {
  const reordered = [
    { ...course[1], id: 901, prerequisite: null },
    { ...course[0], prerequisite: 901 },
  ];
  const requests = renderCourse(reordered);
  await click(/Start session/);
  screen.getByRole("heading", { name: reordered[0].title });
  await click(/Next lesson/);
  screen.getByRole("heading", { name: reordered[1].title });
  screen.getByText("Suggested preparation · " + reordered[0].title);
  await click(/Previous lesson/);
  await click(/Mark as known/);
  expect(requests).toHaveBeenCalledWith(
    "/api/known",
    expect.objectContaining({
      body: JSON.stringify({ unit: 901, known: true }),
    }),
  );
});

it("keeps journal entries for lessons absent from an older course", async () => {
  renderCourse(course, [
    { unit: 99999, step: 3, result: "miss", time: 1, answer: "Another method" },
  ]);
  await click(/^Progress/);
  const entry = screen.getByText(/Concept 99999 \(outside this curriculum\)/, {
    selector: "summary",
  });
  await fireEvent.click(entry);
  screen.getByText("Another method");
  expect(entry.closest("details")?.querySelector("button")).toBeNull();
});
