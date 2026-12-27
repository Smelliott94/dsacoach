import { expect, it } from "vitest";
import { restoreAnswer } from "./answers";
import { recognitionChoices, type Attempt } from "./model";
import course from "../../test-course.mjs";

it("keeps the trace case but never pre-fills an earlier submission", () => {
  const event: Attempt = {
    unit: 0,
    step: 1,
    answer: "7",
    result: "pass",
    time: 1,
    traceIndex: 0,
  };
  const events: Attempt[] = [
    event,
    { ...event, traceIndex: 2, answer: "6", time: 2 },
    { ...event, result: "note", answer: "note", time: 3 },
  ];
  expect(restoreAnswer(events, 0, 1, 3, false)).toMatchObject({
    traceIndex: 2,
    answer: "",
  });
  expect(restoreAnswer(events, 0, 1, 3, true)).toMatchObject({
    traceIndex: 0,
    answer: "",
  });
  expect(restoreAnswer(events, 1, 1, 3, false).answer).toBe("");
});

it("includes the saved selection and the correct pattern exactly once", () => {
  const choice = course[20].title;
  const options = recognitionChoices(course, 0, choice);
  expect(new Set(options).size).toBe(4);
  expect(options).toContain(choice);
  expect(options).toContain(course[0].title);
});

it("starts every spaced review clean and reserves drafts for explicit resume", () => {
  for (let step = 0; step < 5; step++) {
    const previous: Attempt = {
      step,
      unit: 0,
      time: 42,
      traceIndex: 1,
      result: "pass",
      answer: "Old answer",
    };
    const draft = {
      answer: "Unfinished answer",
      choice: "Old choice",
      traceIndex: 1,
      hint: 2,
      supported: true,
      submission: 42,
    };
    const fresh = restoreAnswer([previous], 0, step, 3, false, draft);
    expect(fresh).toMatchObject({
      recall: true,
      pendingDraft: draft,
      hint: 0,
      supported: false,
      choice: "",
      answer: [2, 4].includes(step) ? "def solve(x):\n    pass\n" : "",
    });
  }
});
