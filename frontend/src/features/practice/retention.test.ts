// @vitest-environment jsdom
import {
  cleanup,
  render,
  screen,
  fireEvent,
  waitFor,
} from "@testing-library/svelte";
import { expect, it, vi, afterEach } from "vitest";
import { click } from "../../test-helpers";
import App from "../../App.svelte";
import course from "../../../test-course.mjs";
import { EditorView } from "@codemirror/view";
import { storeDraft } from "../../lib/answers";
afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});
function setup(step = 0) {
  const posts: { url: string; body: any }[] = [];
  let offline = true;
  const puzzle = {
    prompt: "Return the number of entries in the list.",
    constraints: "At most 100 numbers",
    reference: "def solve(x): return len(x)",
    simple: "def solve(x): return sum(1 for _ in x)",
    tests: Array.from({ length: 6 }, (_, n) => ({
      argument: JSON.stringify(Array(n).fill(0)),
      expected: String(n),
    })),
  };
  vi.stubGlobal("scrollTo", vi.fn());
  vi.stubGlobal("fetch", async (url: string, opts: RequestInit) => {
    const body = opts.body && JSON.parse(String(opts.body));
    if (body) posts.push({ url, body });
    const ok = (value: unknown) => ({ ok: true, json: async () => value });
    if (url === "/api/course") return ok(course);
    if (url === "/api/format") return ok({ code: body.code });
    if (url === "/api/assessment/preview")
      return ok({
        model: "gpt-6-luna",
        score: 9,
        strength: "Good reasoning.",
        weakness: "none",
        correctness: 4,
        reasoning: 3,
        complexity: 2,
        limitations: 0,
      });
    if (url === "/api/interview")
      return ok({
        unit: 0,
        id: "sample",
        puzzle,
        attempts: [],
        disputed: false,
      });
    if (url === "/api/interview/grade") {
      if (offline) {
        offline = false;
        throw Error("Offline");
      }
      return ok({
        efficiency: true,
        reasoning: false,
        complexity: true,
        edgeCases: true,
        feedback: "Explain why it works.",
      });
    }
    if (!body)
      return ok({
        events: [
          {
            unit: 0,
            step,
            result: "pass",
            answer: "Hidden submission",
            time: 1,
          },
        ],
      });
    return ok(true);
  });
  render(App);
  return posts;
}
function runner(results: boolean[]) {
  const frame = document.querySelector("iframe")!;
  frame.dispatchEvent(new Event("load"));
  return vi
    .spyOn(frame.contentWindow!, "postMessage")
    .mockImplementation((data: any) => {
      const ok = results.shift();
      queueMicrotask(() =>
        window.dispatchEvent(
          new MessageEvent("message", {
            source: frame.contentWindow,
            origin: "http://127.0.0.1:8766",
            data: { rows: data.tests.map(() => ({ ok })) },
          }),
        ),
      );
    });
}
function writeCode(insert: string) {
  const view = EditorView.findFromDOM(document.querySelector(".cm-content")!)!;
  view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert } });
}
it("freezes the original answer, separates card edits, and logs one override", async () => {
  storeDraft(0, 0, {
    answer: "Hidden draft",
    traceIndex: 0,
    hint: 0,
    supported: false,
    choice: "",
    submission: 1,
  });
  const posts = setup();
  await click(/Continue session/);
  expect((screen.getByRole("textbox") as HTMLTextAreaElement).value).toBe("");
  screen.getByText("Resume saved draft");
  await fireEvent.input(screen.getByRole("textbox"), {
    target: { value: "My own words" },
  });
  await click(/Reveal answer/);
  screen.getByText("Hidden submission");
  await click(/Edit card/);
  await fireEvent.input(screen.getByLabelText("Card answer"), {
    target: { value: "New card" },
  });
  await click(/Save card/);
  await screen.findByText("New card");
  await click(/Suggest rating/);
  await screen.findByText("Good reasoning.");
  expect(posts.map((p) => p.url)).toEqual([
    "/api/study",
    "/api/assessment/preview",
  ]);
  expect(posts[1].body.answer).toBe("My own words");
  await click(/^Hard$/);
  await screen.findByText(/Next review/);
  expect(posts[2].body).toMatchObject({
    rating: "Hard",
    suggestion: "Good",
    answer: "My own words",
    result: "help",
  });
  expect(posts).toHaveLength(3);
});
it("keeps the failure after an edited solution passes", async () => {
  const posts = setup(2);
  await click(/Continue session/);
  const run = runner([false, true]);
  writeCode("def solve(x): return 3");
  await click(/Run tests/);
  await screen.findByText("Tests failed.");
  writeCode(course[0].base.code);
  await click(/Run tests/);
  await screen.findByText("All tests passed.");
  expect(run).toHaveBeenCalledTimes(2);
  await click(/Reveal answer/);
  await click(/^Easy$/);
  await screen.findByText(/Next review/);
  expect(posts.at(-1)?.body).toMatchObject({
    tested: true,
    result: "help",
    assisted: true,
  });
});
it("keeps untested code out of mastery", async () => {
  const posts = setup(4);
  await click(/Continue session/);
  await click(/Reveal answer/);
  await click(/^Good$/);
  await screen.findByText("Practice recorded");
  expect(posts.at(-1)?.body.practiceOnly).toBe(true);
});
it("validates both references, masks the concept and recovers a pending grade", async () => {
  const posts = setup();
  await click(/^Interview$/);
  const run = runner([true, true, true]);
  await click(/Generate problem/);
  await screen.findByText("Explain your solution");
  expect(run).toHaveBeenCalledTimes(2);
  expect(document.querySelector("main img")).toBeNull();
  writeCode("def solve(x): return len(x)");
  await fireEvent.input(screen.getByPlaceholderText(/Why does/), {
    target: { value: "O(1) time and space." },
  });
  await click(/Submit interview/);
  await screen.findByText(/Offline/);
  expect(document.querySelector("iframe")).toBeNull();
  expect(posts.filter((p) => p.url === "/api/study")).toHaveLength(2);
  await click(/Retry GPT grading/);
  await screen.findByText("Explain why it works.");
  expect(document.querySelector("main img")).toBeTruthy();
  expect(posts.at(-1)?.body.attempts).toHaveLength(1);
  await waitFor(() =>
    expect(
      (screen.getByRole("button", { name: /^Progress/ }) as HTMLButtonElement)
        .disabled,
    ).toBe(false),
  );
  await click(/^Progress/);
  await screen.findByText(/0 of 1 independent/);
  expect(posts.every((p) => p.url !== "/api/history")).toBe(true);
});
it("discards inconsistent generated problems before saving", async () => {
  const posts = setup();
  await click(/^Interview$/);
  runner([true, false]);
  await click(/Generate problem/);
  await waitFor(() =>
    expect(screen.getByRole("alert").textContent).toMatch(/failed validation/),
  );
  expect(posts.map((p) => p.url)).toEqual(["/api/interview"]);
});

it("keeps the concept image out of recognition questions until reveal", async () => {
  setup(3);
  await click(/Continue session/);
  expect(document.querySelector(".topic-heading img")).toBeNull();
  expect(document.querySelector(".actions .active")).toBeNull();
  await click(/Reveal answer/);
  expect(
    document.querySelector(".topic-heading img")?.getAttribute("src"),
  ).toBe("/concepts/lion.png");
});
it("keeps a coding shortcut on Run tests and invalidates a pass after an edit", async () => {
  const posts = setup(2);
  await click(/Continue session/);
  runner([true]);
  expect(document.querySelector('[data-key="submit"]')?.textContent).toContain(
    "Run tests",
  );
  writeCode(course[0].base.code);
  await click(/Run tests/);
  await screen.findByText("All tests passed.");
  writeCode("def solve(x): return 0");
  await click(/Reveal answer/);
  await click(/^Easy$/);
  await screen.findByText("Practice recorded");
  expect(posts.at(-1)?.body.practiceOnly).toBe(true);
});
