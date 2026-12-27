export type Problem = {
  frames: {
    line: number;
    cells: Record<string, string[]>;
    state: Record<string, string>;
  }[];
  prompt: string;
  code: string;
  calls: string[];
  exampleNotes?: string[];
  tests: [unknown, unknown][];
};
export type Unit = {
  id: number;
  prerequisite: number | null;
  checkpoint: {
    question: string;
    hint: string;
    why: string;
    cases: { code: string; answer: unknown }[];
  };
  explain: { title: string; instructions: string; example: string };
  recognition: string;
  title: string;
  phase: string;
  lesson: string;
  cost: string;
  base: Problem;
  variant: Problem;
};
export type Attempt = {
  reviewId?: string;
  rating?: import("./study").Rating;
  suggestion?: import("./study").Rating;
  assisted?: boolean;
  tested?: boolean;
  practiceOnly?: boolean;
  traceIndex?: number;
  assessment?: Assessment;
  unit: number;
  step: number;
  time: number;
  result: "pass" | "miss" | "help" | "note";
  answer: string;
};
export const steps = [
  "Explanation",
  "Trace",
  "Implementation",
  "Recognition",
  "Transfer",
];
export const skills = [
  "Understanding",
  "Understanding",
  "Implementation",
  "Recognition",
  "Transfer",
];
const delays = [1, 3, 7, 14, 30, 60, 90];
export const day = 86400000;
export function schedule(
  ids: number[],
  events: Attempt[],
  now: number,
  known: number[] = [],
) {
  const all = ids.map((unit) =>
    steps.map((_, step) => ({
      unit,
      step,
      due: 0,
      level: -1,
      passed: false,
      retained: false,
    })),
  );
  const byId = Object.fromEntries(all.map((row) => [row[0].unit, row]));
  // Replay by submission order. An intervening exercise unlocks one retry,
  // which must not cancel the next day's scheduled recall.
  const again = new Map<
    string,
    { unit: number; step: number; time: number; index: number }
  >();
  let index = 0;
  for (const e of events) {
    if (e.result === "note" || !byId[e.unit]) continue;
    const s = byId[e.unit][e.step];
    if (e.practiceOnly) continue;
    const key = e.unit + ":" + e.step;
    const retry = again.get(key);
    again.delete(key);
    index++;
    if (retry && e.time < s.due) continue;
    if (e.rating === "Again")
      again.set(key, { unit: e.unit, step: e.step, time: e.time, index });
    if (e.rating && e.time < s.due && e.result === "pass") continue;
    s.passed = e.result === "pass";
    s.retained = s.passed && (s.retained || (s.level >= 4 && e.time >= s.due));
    if (e.result === "miss") s.level = 0;
    else if (!s.passed) s.level = e.rating ? 0 : Math.max(s.level, 0);
    else if (!s.due || e.time >= s.due)
      s.level = Math.min(
        delays.length - 1,
        s.level + (e.rating === "Easy" ? 2 : 1),
      );
    s.due = e.time + delays[s.level] * day;
  }
  const active = all.filter((row) => !known.includes(row[0].unit)).flat();
  const reviews = active.filter((s) => s.due).sort((a, b) => a.due - b.due);
  const due = reviews.filter((s) => s.due <= now);
  const repeat = [...again.values()].find(
    (r) => index > r.index && now < r.time + day && !known.includes(r.unit),
  );
  if (repeat) due.unshift(byId[repeat.unit][repeat.step]);
  const next = active.find((s) => !s.due);
  return {
    all,
    byId,
    due,
    next,
    reviews,
    target: due.at(0) ?? next ?? reviews.at(0),
    mastered: all.filter((row) => row.every((s) => s.retained)).length,
  };
}
export function py(x: unknown): string {
  if (Array.isArray(x)) return "[" + x.map(py).join(", ") + "]";
  if (x && typeof x === "object")
    return (
      "{" +
      Object.entries(x)
        .map(([k, v]) => py(k) + ": " + py(v))
        .join(", ") +
      "}"
    );
  return x === null
    ? "None"
    : typeof x === "boolean"
      ? x
        ? "True"
        : "False"
      : JSON.stringify(x);
}

export type Assessment =
  | WrittenAssessment
  | CodeFeedback
  | CodeGrade
  | {
      model: string;
      score?: number;
      walkthrough: string;
      weakness: string;
    };

type CodeFeedback = {
  model: string;
  behavior: string;
  efficiency: string;
  improvement: string;
  weakness: string;
};

export type CodeGrade = CodeFeedback & {
  improved_code: string;
  interview_reason: string;
  interview_code: string;
  score: number;
  correctness: number;
  requirements: number;
  efficiency_points: number;
};

type WrittenAssessment = {
  model: string;
  score: number;
  correctness: number;
  reasoning: number;
  complexity: number;
  limitations: number;
  fundamental: boolean;
  strength: string;
  improvement: string;
  follow_up: string;
  weakness: string;
};

function shuffle<T>(items: T[]) {
  for (let i = items.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [items[i], items[j]] = [items[j], items[i]];
  }
  return items;
}

export function recognitionChoices(
  course: Unit[],
  id: number,
  selected: string,
) {
  const unit = course.find((candidate) => candidate.id === id)!;
  const related = course.filter(
    (candidate) => candidate !== unit && candidate.phase === unit.phase,
  );
  const others = course.filter((candidate) => candidate.phase !== unit.phase);
  const pool = [...shuffle(related), ...shuffle(others)].map(
    (candidate) => candidate.title,
  );
  const distractors = pool.slice(0, 3);
  if (pool.indexOf(selected) >= 3) distractors[2] = selected;
  return shuffle([unit.title, ...distractors]);
}

export function isCodingStep(step: number) {
  return step === 2 || step === 4;
}
