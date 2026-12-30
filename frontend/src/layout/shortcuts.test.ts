// @vitest-environment jsdom
import {
  render,
  fireEvent,
  screen,
  cleanup,
  waitFor,
} from "@testing-library/svelte";
import { afterEach, expect, it, vi } from "vitest";
import { EditorView } from "@codemirror/view";
import { selectedCompletion } from "@codemirror/autocomplete";
import App from "../App.svelte";
import course from "../../test-course.mjs";

afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});
async function setup(codeGrade?: object) {
  const posts: { url: string; body: any }[] = [];
  vi.stubGlobal("scrollTo", vi.fn());
  vi.stubGlobal("fetch", async (url: string, opts: RequestInit) => {
    const body = opts.body && JSON.parse(String(opts.body));
    if (body) posts.push({ url, body });
    if (url === "/api/assessment/code")
      return { ok: true, json: async () => codeGrade };
    return {
      ok: true,
      json: async () =>
        url === "/api/course" ? course : (body ?? { events: [] }),
    };
  });
  render(App);
  await screen.findByText(/Start session/);
  return posts;
}
const key = (
  key: string,
  options: KeyboardEventInit = {},
  target: Element = document.body,
) => fireEvent.keyDown(target, { key, ...options });
const submit = { ctrlKey: true };

it("runs visible walkthroughs, navigates and searches without taking typing keys", async () => {
  await setup();
  await key("Enter");
  await key("ArrowRight");
  screen.getByText(/WALKTHROUGH · 2 /);
  await key("r");
  screen.getByText(/WALKTHROUGH · 1 /);
  await key(" ");
  screen.getByRole("button", { name: "Pause" });
  await key(" ");
  await key("]");
  screen.getByRole("heading", { name: course[1].title });
  await key("[");
  await key("g");
  await key("s");
  await key("/");
  const search = screen.getByRole("textbox");
  expect(document.activeElement).toBe(search);
  for (const k of "gtr[]?/") expect(await key(k, {}, search)).toBe(true);
  await key("Escape", {}, search);
  expect(document.activeElement).not.toBe(search);
});
it("respects validation, hints, manual grading, repeat suppression and journal focus", async () => {
  const posts = await setup();
  await key("g");
  await key("p");
  const answer = screen.getByRole("textbox");
  await key("Enter", submit, answer);
  await fireEvent.input(answer, { target: { value: "Invariant" } });
  await key("H", { ...submit, shiftKey: true }, answer);
  await key("Enter", submit, answer);
  await fireEvent.click(screen.getByText("Yes, all three"));
  await screen.findByText("Completed with support");
  await key("Enter", { ...submit, repeat: true });
  const journal = screen.getByPlaceholderText(
    "What would you remember next time?",
  );
  await fireEvent.input(journal, { target: { value: "Review tomorrow" } });
  await key("Enter", submit, journal);
  await screen.findByText("Journal entry saved.");
  expect(posts.map((p) => [p.url, p.body.result])).toEqual([
    ["/api/history", "help"],
    ["/api/history", "note"],
  ]);
  await key("Enter", submit);
  screen.getByText(course[0].checkpoint.question);
});
it("protects unfinished timed challenges and selects only outside text fields", async () => {
  const posts = await setup();
  await key("g");
  await key("c");
  const timer = screen.getByRole("checkbox");
  await fireEvent.click(timer);
  await key("2", {}, timer);
  const answer = screen.getByRole("textbox");
  await key("1", {}, answer);
  expect(document.querySelector('[data-key="choice-2"].active')).toBeTruthy();
  vi.stubGlobal(
    "confirm",
    vi.fn(() => false),
  );
  await key("g");
  await key("t");
  expect(confirm).toHaveBeenCalledOnce();
  await fireEvent.input(answer, { target: { value: "Linear scan" } });
  await key("Enter", submit, answer);
  await screen.findByPlaceholderText("What would you remember next time?");
  expect(posts).toHaveLength(1);
  expect(posts[0].body.answer).toMatch(/ — Linear scan$/);
});
it("cycles Python suggestions, accepts, indents, undoes and submits once", async () => {
  const posts = await setup();
  await key("g");
  await key("p");
  await key("]");
  await key("]");
  // jsdom has no layout engine for CodeMirror's cursor and tooltip.
  const createRange = document.createRange.bind(document);
  vi.spyOn(document, "createRange").mockImplementation(() =>
    Object.assign(createRange(), {
      getClientRects: () => [],
      getBoundingClientRect: () => new DOMRect(),
    }),
  );
  const examples = document.querySelectorAll(".test-examples pre");
  expect(Array.from(examples, (example) => example.textContent)).toEqual([
    "solve([3, 8, 2, 5]) → 8",
    "solve([-6, -2, -9]) → -2",
    "solve([4, 7, 7, 1]) → 7",
  ]);
  expect(document.querySelectorAll(".test-examples p")).toHaveLength(3);
  const editor = document.querySelector<HTMLElement>(".cm-content")!;
  const view = EditorView.findFromDOM(editor)!;
  const press = (k: string, opts: KeyboardEventInit = {}) =>
    key(k, opts, editor);
  const code = () => view.state.doc.toString();
  view.focus();
  view.dispatch({
    changes: { from: 0, to: view.state.doc.length, insert: "ra" },
    selection: { anchor: 2 },
  });
  await press(" ", { ctrlKey: true, code: "Space", keyCode: 32 });
  const selected = () => selectedCompletion(view.state)?.label;
  await waitFor(() => expect(selected()).toBeTruthy());
  const first = selected();
  await press("Tab");
  expect(selected()).not.toEqual(first);
  await press("Tab", { shiftKey: true });
  expect(selected()).toEqual(first);
  await press("Enter");
  expect(code()).toEqual(first);
  await press(" ", { ctrlKey: true, code: "Space", keyCode: 32 });
  await waitFor(() => expect(selected()).toBeTruthy());
  await press("Escape", { keyCode: 27 });
  expect(selected()).toBeUndefined();
  expect(view.hasFocus).toBe(true);
  await press("Tab", { keyCode: 9 });
  expect(code()).toEqual("    " + first);
  await press("z", { ...submit, keyCode: 90 });
  expect(code()).toEqual(first);
  await press("Tab");
  await press("Tab", { shiftKey: true });
  expect(code()).toEqual(first);
  await press("Tab");
  expect(code()).toEqual("    " + first);
  const frame = document.querySelector("iframe")!;
  frame.dispatchEvent(new Event("load"));
  const runner = vi.spyOn(frame.contentWindow!, "postMessage");
  for (const k of ["c", "v"]) expect(await press(k, submit)).toBe(true);
  await press("F", { ...submit, shiftKey: true });
  await press("Enter", submit);
  await press("Enter", submit);
  expect(posts.map((p) => p.url)).toEqual(["/api/format", "/api/format"]);
  expect(posts[1].body.code).toBe("    " + first);
  await waitFor(() => expect(runner).toHaveBeenCalledOnce());
  window.dispatchEvent(
    new MessageEvent("message", {
      source: frame.contentWindow,
      origin: "http://127.0.0.1:8766",
      data: {
        rows: [
          { ok: true, input: "[3]", got: "3", want: "3" },
          { ok: false, input: "[]", got: "0", want: "None" },
        ],
      },
    }),
  );
  await screen.findByText(/Tests failed/);
  expect(document.querySelector(".test-pass")?.textContent).toContain(
    "✓ Passed",
  );
  expect(document.querySelector(".test-fail")?.textContent).toMatch(
    /✗ Failed.*expected None/,
  );
  await key("]");
  expect(document.querySelector("iframe")).toBeNull();
  await key("[");
  const freshFrame = document.querySelector("iframe")!;
  expect(freshFrame).not.toBe(frame);
  const freshRunner = vi.spyOn(freshFrame.contentWindow!, "postMessage");
  screen.getByText(/Tests failed/);
  expect(document.querySelector(".test-fail")?.textContent).toContain(
    "expected None",
  );
  expect(posts).toHaveLength(2);
  const retry = EditorView.findFromDOM(document.querySelector(".cm-content")!)!;
  expect(retry.state.doc.toString()).toEqual("    " + first);
  const updated = course[0].base.code;
  retry.dispatch({
    changes: { from: 0, to: retry.state.doc.length, insert: updated },
  });
  await screen.findByText(/Code changed/);
  expect(screen.queryByText(/Submit & continue/)).toBeNull();
  expect(document.querySelector(".test-fail")).toBeNull();
  await fireEvent.click(screen.getByRole("button", { name: "Run tests" }));
  expect(freshRunner).not.toHaveBeenCalled();
  freshFrame.dispatchEvent(new Event("load"));
  await waitFor(() => expect(freshRunner).toHaveBeenCalledOnce());
  window.dispatchEvent(
    new MessageEvent("message", {
      source: freshFrame.contentWindow,
      origin: "http://127.0.0.1:8766",
      data: { rows: [{ ok: true, input: "[]", got: "None", want: "None" }] },
    }),
  );
  await screen.findByText(/All tests passed/);
  expect(posts.filter((p) => p.url === "/api/history")).toHaveLength(0);
  expect(document.querySelector(".cm-content")).toBeTruthy();
  await fireEvent.click(screen.getByText(/Submit & continue/));
  await screen.findByRole("heading", { name: "Recognition" });
  const saved = posts.filter((p) => p.url === "/api/history");
  expect(saved).toHaveLength(1);
  expect(saved[0].body).toMatchObject({
    step: 2,
    result: "help",
    answer: updated,
  });
  await key("[");
  screen.getByText("Completed with support");
  screen.getByText("Grade with GPT");
});

it("filters shortcut help and suspends app actions while it is open", async () => {
  await setup();
  const dialog = document.querySelector("dialog")!;
  dialog.showModal = () => {
    dialog.open = true;
  };
  dialog.close = () => {
    dialog.open = false;
  };
  await key("?", { shiftKey: true });
  const search = screen.getByLabelText("Search shortcuts");
  expect(document.activeElement).toBe(search);
  await fireEvent.input(search, { target: { value: "indent" } });
  screen.getByText("Indent or outdent Python");
  expect(screen.queryByText("Select a recognition answer")).toBeNull();
  await key("g");
  await key("r");
  screen.getByRole("heading", { name: "Today" });
  await fireEvent.click(screen.getByRole("button", { name: "Close" }));
  expect(dialog.open).toBe(false);
});

it("traces the recursive call stack and rotates inputs only after attempts", async () => {
  const posts = await setup();
  await key("Enter");
  await key("]");
  await fireEvent.click(screen.getByRole("button", { name: /Test my recall/ }));
  await key("]");
  const checkpoint = course[1].checkpoint;
  screen.getByText(checkpoint.question);
  screen.getByText(/x = 4.*def descend/);
  expect(screen.queryByText(course[1].base.prompt)).toBeNull();
  expect(screen.queryByText(checkpoint.why)).toBeNull();

  const answer = screen.getByRole("textbox");
  await fireEvent.input(answer, { target: { value: "24" } });
  await key("Enter", submit, answer);
  await screen.findByText("Expected [4, 3, 2]");
  screen.getByText(checkpoint.why);
  const journal = screen.getByPlaceholderText(
    "What would you remember next time?",
  );
  await fireEvent.input(journal, {
    target: { value: "Trace the pending calls" },
  });
  await key("Enter", submit, journal);
  await screen.findByText("Journal entry saved.");
  await fireEvent.click(screen.getByText("Retry with support"));
  screen.getByText(/x = 6.*def descend/);
  screen.getByText(checkpoint.hint);
  const retry = screen.getByRole("textbox");
  await fireEvent.input(retry, { target: { value: "[6,5,4,3,2]" } });
  await key("Enter", submit, retry);
  await screen.findByText("Completed with support");
  expect(posts.map((p) => p.body.result)).toEqual(["miss", "note", "help"]);
});

it("restores individual lesson drafts and protects inactive work on exit", async () => {
  const posts = await setup();
  const confirmExit = vi.fn(() => false);
  vi.stubGlobal("confirm", confirmExit);
  const tab = async (name: string) =>
    fireEvent.click(screen.getByRole("button", { name }));
  const editor = () =>
    EditorView.findFromDOM(document.querySelector(".cm-content")!)!;
  await key("g");
  await key("p");
  await tab("Implementation");
  const code = "def solve(x):\n    best = None\n";
  const view = editor();
  view.dispatch({
    changes: { from: 0, to: view.state.doc.length, insert: code },
  });
  await tab("Recognition");
  await key("2");
  const selected = document.querySelector(".actions .active")!.textContent;
  await fireEvent.input(screen.getByRole("textbox"), {
    target: { value: "My clue" },
  });
  await tab("Transfer");
  expect(editor().state.doc.toString()).toContain("pass");
  await tab("Implementation");
  expect(editor().state.doc.toString()).toBe(code);
  await tab("Implementation");
  expect(editor().state.doc.toString()).toBe(code);
  await tab("Recognition");
  expect(document.querySelector(".actions .active")!.textContent).toBe(
    selected,
  );
  expect((screen.getByRole("textbox") as HTMLTextAreaElement).value).toBe(
    "My clue",
  );
  await tab("Trace");
  expect(confirmExit).not.toHaveBeenCalled();
  await tab("Change topic");
  expect(confirmExit).not.toHaveBeenCalled();
  await fireEvent.click(screen.getByText(course[1].title));
  await fireEvent.click(screen.getByRole("button", { name: /Test my recall/ }));
  await tab("Implementation");
  expect(editor().state.doc.toString()).toContain("pass");
  expect(posts).toHaveLength(0);
  cleanup();
  await setup();
  await key("g");
  await key("p");
  await tab("Implementation");
  expect(editor().state.doc.toString()).toBe(code);
  await tab("Recognition");
  expect(
    document
      .querySelector(".actions .active")!
      .textContent?.trim()
      .slice(1)
      .trim(),
  ).toEqual(selected?.trim().slice(1).trim());
  expect((screen.getByRole("textbox") as HTMLTextAreaElement).value).toBe(
    "My clue",
  );
});

it("keeps Transfer editable on runtime errors and records a miss only on finish", async () => {
  const posts = await setup();
  await key("g");
  await key("p");
  await fireEvent.click(screen.getByRole("button", { name: "Transfer" }));
  const frame = document.querySelector("iframe")!;
  frame.dispatchEvent(new Event("load"));
  const runner = vi.spyOn(frame.contentWindow!, "postMessage");
  for (const system of [true, false]) {
    await fireEvent.click(screen.getByRole("button", { name: "Run tests" }));
    await waitFor(() => expect(runner).toHaveBeenCalledTimes(system ? 1 : 2));
    const error = system ? "Worker unavailable" : "SyntaxError";
    window.dispatchEvent(
      new MessageEvent("message", {
        source: frame.contentWindow,
        origin: "http://127.0.0.1:8766",
        data: { system, error },
      }),
    );
    await screen.findByText(error);
    expect(document.querySelector(".cm-content")).toBeTruthy();
    if (system) expect(screen.queryByText(/Submit & finish/)).toBeNull();
  }
  expect(posts.filter((p) => p.url === "/api/history")).toHaveLength(0);
  await fireEvent.click(screen.getByText(/Submit & finish/));
  await screen.findByRole("heading", { name: "Today" });
  expect(posts.at(-1)?.body).toMatchObject({ step: 4, result: "miss" });
});

it("grades the draft, shows both approaches, and submits only the matching grade", async () => {
  const grade = {
    model: "gpt-6-luna",
    score: 10,
    correctness: 6,
    requirements: 2,
    efficiency_points: 2,
    behavior: "Updates the largest value.",
    efficiency: "One linear pass.",
    improvement: "Use a running maximum.",
    improved_code: course[0].base.code,
    interview_reason: "Start with the first value when present.",
    interview_code:
      "def solve(x):\n    if not x: return None\n    best=x[0]\n    for v in x:\n        if v>best: best=v\n    return best",
    weakness: "none",
  };
  const posts = await setup(grade);
  await key("g");
  await key("p");
  await key("]");
  await key("]");
  const view = EditorView.findFromDOM(document.querySelector(".cm-content")!)!;
  const change = (insert: string) =>
    view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert } });
  change(grade.improved_code);
  await fireEvent.click(screen.getByText("Grade with GPT"));
  await screen.findByText("10/10 · Implementation");
  expect(posts[0].body.test_result).toBeNull();
  expect(screen.getByText("Interview recommendation")).toBeTruthy();
  expect(
    Array.from(
      document.querySelectorAll(".feedback pre code"),
      (el) => el.textContent,
    ),
  ).toEqual([grade.improved_code.trimEnd(), grade.interview_code]);
  expect(screen.queryByText("Try explaining this")).toBeNull();
  change(grade.interview_code);
  await screen.findByText("Grade with GPT");
  expect(document.querySelector(".feedback")).toBeNull();
  const frame = document.querySelector("iframe")!;
  frame.dispatchEvent(new Event("load"));
  const runner = vi.spyOn(frame.contentWindow!, "postMessage");
  await fireEvent.click(screen.getByRole("button", { name: "Run tests" }));
  await waitFor(() => expect(runner).toHaveBeenCalledOnce());
  window.dispatchEvent(
    new MessageEvent("message", {
      source: frame.contentWindow,
      origin: "http://127.0.0.1:8766",
      data: { rows: [{ ok: true, input: "[]", got: "None", want: "None" }] },
    }),
  );
  await screen.findByText(/All tests passed/);
  await fireEvent.click(screen.getByText("Grade with GPT"));
  await screen.findByText("10/10 · Implementation");
  expect(posts.at(-1)?.body.test_result).toBe("passed");
  expect(posts.some((p) => p.url === "/api/history")).toBe(false);
  await fireEvent.click(screen.getByText(/Submit & continue/));
  await screen.findByRole("heading", { name: "Recognition" });
  expect(posts.at(-1)?.body).toMatchObject({
    answer: grade.interview_code,
    assessment: grade,
    result: "help",
  });
});
