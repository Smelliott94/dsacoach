import { it, expect } from "vitest";
import { schedule, day, type Attempt } from "./model";
it("requires delayed independent success and prioritises due work", () => {
  const events: Attempt[] = [];
  let time = 100;
  for (const gap of [1, 3, 7, 14, 30, 60, 90]) {
    for (let step = 0; step < 5; step++)
      events.push({ unit: 0, step, time, result: "pass", answer: "" });
    const result = schedule([0, 1], events, time);
    expect(result.mastered).toBe(gap >= 60 ? 1 : 0);
    expect(result.next?.unit).toBe(1);
    time += gap * day;
    expect(schedule([0, 1], events, time - 1).due).toHaveLength(0);
    expect(schedule([0, 1], events, time).due).toHaveLength(5);
  }
  events.push({ unit: 0, step: 1, time, result: "miss", answer: "" });
  expect(schedule([0, 1], events, time).mastered).toBe(0);
  expect(schedule([0, 1], events, time).all[0][1].due).toBe(time + day);
});
it("never promotes assisted work", () => {
  const events: Attempt[] = Array.from({ length: 20 }, (_, i) => ({
    unit: 0,
    step: 2,
    time: i * day,
    result: "help",
    answer: "",
  }));
  expect(schedule([0], events, 30 * day).all[0][2].level).toBe(0);
});

it("excludes known concepts from due, new and future work without changing results", () => {
  const events: Attempt[] = [
    { unit: 0, step: 0, time: 1, result: "pass", answer: "" },
  ];
  const plan = schedule([0, 1], events, 2 * day, [0]);
  expect(plan.due).toEqual([]);
  expect(plan.reviews).toEqual([]);
  expect(plan.target?.unit).toBe(1);
  expect(plan.all[0][0].passed).toBe(true);
  expect(plan.mastered).toBe(0);
  expect(schedule([0], events, 1, [0]).target).toBeUndefined();
  expect(schedule([0], events, 2 * day).target?.due).toBe(day + 1);
});

it("keeps reviews on stable IDs when lessons move", () => {
  const events: Attempt[] = [
    { unit: 0, step: 2, time: 1, result: "pass", answer: "" },
  ];
  const plan = schedule([802, 0, 5], events, 1, [802]);
  expect(plan.reviews[0].unit).toBe(0);
  expect(plan.byId[0][2].passed).toBe(true);
  expect(plan.byId[802][2].passed).toBe(false);
  expect(plan.next?.unit).toBe(0);
});
