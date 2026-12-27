import { expect, it } from "vitest";
import { day, schedule, type Attempt } from "./model";
import { readiness, type Interview, type Rating } from "./study";
import course from "../test-course.mjs";
import { mascotFile, mascots } from "./Concept.svelte";
import { readFileSync } from "node:fs";

it("matches each concept to a distinct offline animal with the same initial", () => {
  const files = new Set<string>();
  for (const { id, title } of course) {
    const concept = title.replace(/^In-place /, "");
    const animal = mascots[id];
    expect(animal?.[0], title).toBe(concept[0].toUpperCase());
    const file = mascotFile(animal);
    expect(files.has(file), title).toBe(false);
    files.add(file);
    expect(
      readFileSync("public/concepts/" + file).toString("ascii", 1, 4),
    ).toBe("PNG");
  }
});

function review(time: number, rating: Rating): Attempt {
  return {
    unit: 0,
    step: 0,
    answer: "",
    time,
    rating,
    result: rating === "Again" ? "miss" : rating === "Hard" ? "help" : "pass",
  };
}
it("spaces ratings and keeps next-day retries after a same-day success", () => {
  const first = review(10, "Good");
  const miss = review(10 + day, "Again");
  const next = { ...review(11 + day, "Good"), step: 1 };
  const plan = (events: Attempt[]) => schedule([0], events, day + 20);
  expect(plan([first]).target?.step).toBe(0);
  expect(plan([first, miss]).due).toHaveLength(0);
  expect(plan([first, miss, next]).due[0].step).toBe(0);
  const retried = plan([first, miss, next, review(12 + day, "Easy")]);
  expect(retried.due).toHaveLength(0);
  expect(retried.byId[0][0].due).toBe(10 + 2 * day);
  expect(plan([first, review(10 + day, "Easy")]).byId[0][0].due).toBe(
    10 + 8 * day,
  );
  expect(plan([first, review(10 + day, "Hard")]).byId[0][0].due).toBe(
    10 + 2 * day,
  );
  expect(
    plan([first, { ...review(10 + day, "Good"), practiceOnly: true }])
      .byId[0][0].due,
  ).toBe(10 + day);
});
it("brings an assisted 90-day review back tomorrow", () => {
  let due = 5;
  const events: Attempt[] = [];
  for (let i = 0; i < 7; i++) {
    events.push(review(due, "Good"));
    due = schedule([0], events, due).byId[0][0].due;
  }
  expect(due - events.at(-1)!.time).toBe(90 * day);
  events.push({ ...review(due, "Easy"), result: "help", assisted: true });
  expect(schedule([0], events, due).byId[0][0]).toMatchObject({
    due: due + day,
    retained: false,
  });
});
it("measures only first attempts, with a 20 problem window and targeted follow-ups", () => {
  const grade = {
    reasoning: true,
    efficiency: true,
    edgeCases: true,
    complexity: true,
    feedback: "ok",
  };
  const attempt = {
    time: 0,
    passed: true,
    code: "",
    explanation: "",
    gaveUp: false,
    grade,
  };
  const items = Array.from(
    { length: 21 },
    (_, time) =>
      ({ unit: time, attempts: [{ ...attempt, time }] }) as Interview,
  );
  items[0].attempts[0].passed = false;
  items[20].attempts[0].grade = { ...grade, reasoning: false };
  items[20].attempts.push(attempt);
  expect(readiness(items, 2 * day).passed).toBe(19);
  expect(readiness(items, 2 * day).due.map((i) => i.unit)).toEqual([0, 20]);
  items[0].disputed = true;
  items[20].attempts[0].grade = null;
  expect(readiness(items, 2 * day).due).toEqual([]);
  expect(readiness(items, 2 * day).recent).toHaveLength(19);
});
