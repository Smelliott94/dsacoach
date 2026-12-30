// @vitest-environment jsdom
import { render } from "@testing-library/svelte";
import { beforeEach, afterEach, it, expect, vi } from "vitest";
import course from "../test-course.mjs";
import { api } from "./lib/api";
import { StudySession } from "./session.svelte";
import App from "./App.svelte";

const id = course[0].id;
let session: StudySession;

beforeEach(() => {
  vi.stubGlobal("scrollTo", vi.fn());
  vi.spyOn(api, "record").mockResolvedValue(true);
  session = new StudySession();
  session.progress.course = course;
  session.navigation.go("Practice", id, 0);
});
afterEach(() => {
  localStorage.clear();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

it("retains tab identity and cancels leaving a lesson with inactive edits", () => {
  const nav = session.navigation;
  const first = nav.exercise;
  first.answer = "prefix";
  first.editing = true;
  nav.go("Practice", id, 1);
  vi.stubGlobal("confirm", () => false);
  expect(nav.go("Today")).toBe(false);
  expect(nav.exercise.step).toBe(1);
  nav.go("Practice", id, 0);
  expect(nav.exercise).toBe(first);
  expect(nav.exercise.answer).toBe("prefix");
});

it("restores a draft but starts a clean retry after submission", async () => {
  const { navigation, practice } = session;
  practice.exercise.answer = "prefix";
  practice.autosave();
  navigation.go("Today");
  navigation.go("Practice", id, 0);
  expect(practice.exercise.answer).toBe("prefix");
  await practice.grade(true);
  navigation.go("Practice", id, 0, true);
  expect(practice.exercise.answer).toBe("");
  expect(practice.exercise.done).toBe(false);
  expect(practice.exercise.recall).toBe(false);
  expect(practice.exercise.pendingDraft).toBeUndefined();
});

it("keeps the answer editable and progress unchanged when saving fails", async () => {
  vi.mocked(api.record).mockRejectedValueOnce(Error("offline"));
  session.practice.exercise.answer = "prefix";
  await session.practice.grade(true);
  expect(session.progress.events).toEqual([]);
  expect(session.practice.exercise.done).toBe(false);
  expect(session.practice.exercise.answer).toBe("prefix");
  expect(session.notice).toContain("offline");
  expect(session.busy).toBe(false);
});

it("replaces the assessed attempt in place and keeps its reactive identity", async () => {
  const { practice, progress } = session;
  await practice.grade(true);
  const assessment = { model: "test", walkthrough: "steps", weakness: "none" };
  await practice.saveReview({ ...progress.events[0], assessment });
  expect(progress.events).toHaveLength(1);
  expect(progress.events[0].assessment).toEqual(assessment);
  expect(practice.exercise.current).toBe(progress.events[0]);
});

it("discards cached lesson tabs and formatted code after restoring history", async () => {
  const { navigation, runner, backup, progress } = session;
  navigation.exercise.answer = "old";
  navigation.go("Practice", id, 1);
  runner.historyCode[0] = "old";
  vi.stubGlobal("confirm", () => true);
  vi.spyOn(api, "restore").mockResolvedValue(true);
  vi.spyOn(api, "history").mockResolvedValue({
    version: 2,
    known: [id],
    events: [],
  });
  await backup.restore({ text: async () => "{}" } as File);
  expect(progress.known).toEqual([id]);
  expect(runner.historyCode).toEqual({});
  navigation.go("Practice", id, 0);
  expect(navigation.exercise.answer).toBe("");
});

it("grades a correct response as assisted at the five-minute deadline", async () => {
  vi.useFakeTimers();
  session.now = Date.now();
  session.navigation.timed = true;
  session.navigation.go("Challenge", id, 3);
  expect(session.navigation.remaining).toBe(300);
  session.now += 300000;
  expect(session.navigation.remaining).toBe(0);
  await session.practice.grade(true);
  expect(session.progress.events[0].result).toBe("help");
});

it("blocks submission when the answer no longer matches the test report", async () => {
  session.navigation.go("Practice", id, 2);
  const exercise = session.practice.exercise;
  exercise.report = {
    code: exercise.answer,
    rows: [{ input: "1", want: "1", got: "1", ok: true }],
  };
  expect(exercise.verdict).toBe(true);
  exercise.answer += "\n";
  expect(exercise.verdict).toBeUndefined();
  await session.practice.submitCode();
  expect(api.record).not.toHaveBeenCalled();
});

it("clears the session clock on unmount", () => {
  vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] });
  vi.spyOn(api, "course").mockResolvedValue(course);
  vi.spyOn(api, "history").mockResolvedValue({ version: 2, events: [] });
  const before = vi.getTimerCount();
  const app = render(App);
  expect(vi.getTimerCount()).toBe(before + 1);
  app.unmount();
  expect(vi.getTimerCount()).toBe(before);
});
