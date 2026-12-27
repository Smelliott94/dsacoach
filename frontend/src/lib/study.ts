import { day, type Attempt, type Assessment } from "./model";
export const ratings = ["Again", "Hard", "Good", "Easy"] as const;
export type Rating = (typeof ratings)[number];
export type Card = { id: string; text: string };
export type Puzzle = {
  prompt: string;
  constraints: string;
  reference: string;
  simple: string;
  tests: { argument: string; expected: string }[];
};
export type Grade = {
  efficiency: boolean;
  reasoning: boolean;
  complexity: boolean;
  edgeCases: boolean;
  feedback: string;
};
export type Submission = {
  time: number;
  code: string;
  explanation: string;
  passed: boolean;
  gaveUp: boolean;
  grade?: Grade | null;
};
export type Interview = {
  id: string;
  unit: number;
  puzzle: Puzzle;
  attempts: Submission[];
  disputed: boolean;
};
export type RecordData = Card | Interview;

export function suggested(review: Assessment): Rating {
  const score = "score" in review ? (review.score ?? 0) : 0;
  return ("fundamental" in review && review.fundamental) || score < 5
    ? "Again"
    : score < 8
      ? "Hard"
      : score === 10
        ? "Easy"
        : "Good";
}
export function outcome(
  rating: Rating,
  assisted: boolean,
  incorrect: boolean,
): Attempt["result"] {
  return incorrect || rating === "Again"
    ? "miss"
    : assisted || rating === "Hard"
      ? "help"
      : "pass";
}
export function success(a: Submission) {
  const g = a.grade;
  return !!(
    a.passed &&
    !a.gaveUp &&
    g?.efficiency &&
    g.reasoning &&
    g.complexity &&
    g.edgeCases
  );
}
export function readiness(items: Interview[], now: number) {
  const completed = items
    .filter(
      (i) => !i.disputed && (i.attempts[0]?.grade || i.attempts[0]?.gaveUp),
    )
    .sort((a, b) => b.attempts[0].time - a.attempts[0].time);
  const recent = completed.slice(0, 20);
  const latest = new Map<number, Interview>();
  for (const i of completed) if (!latest.has(i.unit)) latest.set(i.unit, i);
  const due = [...latest.values()]
    .filter((i) => !success(i.attempts[0]) && i.attempts[0].time + day <= now)
    .reverse();
  return {
    recent,
    due,
    passed: recent.filter((i) => success(i.attempts[0])).length,
    topics: new Set(recent.map((i) => i.unit)).size,
  };
}
