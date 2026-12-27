import { isCodingStep, type Attempt } from "./model";

export function submittedAnswer(event: Attempt) {
  const split = event.step === 3 ? event.answer.indexOf(" — ") : -1;
  return split < 0
    ? { answer: event.answer, choice: "" }
    : {
        choice: event.answer.slice(0, split),
        answer: event.answer.slice(split + 3),
      };
}

export type Draft = {
  answer: string;
  choice: string;
  traceIndex: number;
  hint: number;
  supported: boolean;
  submission: number;
};

function key(unit: number, step: number) {
  return `dsacoach.draft.v1.${unit}.${step}`;
}

export function loadDraft(
  unit: number,
  step: number,
  submission: number,
): Draft | undefined {
  const raw = localStorage.getItem(key(unit, step));
  if (!raw) return;
  const data = JSON.parse(raw);
  if (
    data?.submission === submission &&
    typeof data.answer === "string" &&
    typeof data.choice === "string" &&
    typeof data.supported === "boolean" &&
    Number.isInteger(data.hint) &&
    Number.isInteger(data.traceIndex)
  )
    return data;
}

export function storeDraft(unit: number, step: number, draft?: Draft) {
  if (draft) localStorage.setItem(key(unit, step), JSON.stringify(draft));
  else localStorage.removeItem(key(unit, step));
}

export function starter(step: number) {
  return isCodingStep(step) ? "def solve(x):\n    pass\n" : "";
}

export function restoreAnswer(
  events: Attempt[],
  unit: number,
  step: number,
  caseCount: number,
  retry: boolean,
  draft?: Draft,
) {
  const attempts = events.filter(
    (e) => e.unit === unit && e.step === step && e.result !== "note",
  );
  const last = attempts.at(-1);
  let traceIndex = 0;
  // A fresh review must never hydrate a previous submission or draft.
  const recall = !!last && !retry;
  const pendingDraft = recall ? draft : undefined;
  if (last) draft = undefined;
  if (step === 1) {
    const index = draft?.traceIndex ?? last?.traceIndex;
    traceIndex =
      index !== undefined && index >= 0 && index < caseCount
        ? (index + Number(retry)) % caseCount
        : attempts.length % caseCount;
    // Trace values only make sense for the input they were written against.
    if (draft?.traceIndex !== traceIndex) draft = undefined;
  }

  return {
    recall,
    pendingDraft,
    answer: draft?.answer ?? starter(step),
    choice: draft?.choice ?? "",
    hint: draft?.hint ?? 0,
    supported: draft?.supported ?? false,
    traceIndex,
  };
}
