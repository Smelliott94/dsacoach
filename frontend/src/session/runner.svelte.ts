import { runPython, testVerdict } from "../lib/runtime";
import { api } from "../lib/api";
import { isCodingStep, type Attempt } from "../lib/model";
import type { PracticeSession } from "./practice.svelte";
import type { SessionState } from "./state";

export class CodeRunner {
  constructor(
    private readonly shared: SessionState,
    private readonly practice: PracticeSession,
  ) {}
  frame = $state<HTMLIFrameElement>()!;
  historyCode = $state<Record<number, string>>({});
  openSubmission = async (e: Attempt, index: number) => {
    if (
      e.result === "note" ||
      !isCodingStep(e.step) ||
      index in this.historyCode
    )
      return;
    try {
      const cache = this.historyCode;
      const result = await api.format(e.answer);
      cache[index] = result.code ?? e.answer;
    } catch {
      this.shared.notice =
        "Unable to format this submission. Reopen it to retry.";
    }
  };
  formatDraft = async () => {
    const original = this.practice.exercise.answer;
    this.shared.busy = true;
    this.shared.notice = "";
    try {
      const result = await api.format(original);
      if (original !== this.practice.exercise.answer) return false;
      if (result.code === null)
        this.shared.notice =
          "Ruff could not parse this draft. Your code is unchanged.";
      else this.practice.exercise.answer = result.code;
      return true;
    } catch {
      this.shared.notice =
        "Ruff is unavailable. Check that the local Python dependencies are installed.";
      return false;
    } finally {
      this.shared.busy = false;
    }
  };
  run = async () => {
    if (!(await this.formatDraft())) return;
    this.shared.busy = true;
    this.practice.exercise.report = undefined;
    try {
      this.practice.exercise.report = await runPython(
        this.frame,
        this.practice.exercise.answer,
        $state.snapshot(this.practice.problem.tests),
      );
      if (testVerdict(this.practice.exercise.report) === false) {
        this.practice.exercise.failed = true;
        this.practice.exercise.supported = true;
      }
    } finally {
      this.shared.busy = false;
    }
  };
}
