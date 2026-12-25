import { expect, it } from "vitest";
import { restoreAnswer } from "./answers";
import { recognitionChoices, type Attempt } from "./model";
import course from "../../curriculum/course.json";

it("keeps trace answers paired with their original case on retry", () => {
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
    answer: "6",
  });
  expect(restoreAnswer(events, 0, 1, 3, true)).toMatchObject({
    traceIndex: 0,
    answer: "7",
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
