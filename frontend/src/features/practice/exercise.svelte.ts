import {
  restoreAnswer,
  submittedAnswer,
  starter,
  storeDraft,
  type Draft,
} from "../../lib/answers";
import {
  recognitionChoices,
  type Attempt,
  type Unit,
  type CodeGrade,
} from "../../lib/model";
import { testVerdict, type TestReport } from "../../lib/runtime";

// Each lesson tab owns its inputs and grading state, including any unsaved edits.
export class Exercise {
  readonly step: number;
  constructor(step: number) {
    this.step = step;
    this.answer = starter(step);
  }
  answer = $state("");
  report = $state<TestReport>();
  tested = $derived(
    this.report?.code === this.answer ? this.report : undefined,
  );
  verdict = $derived(testVerdict(this.tested));
  preview = $state<{ code: string; grade: CodeGrade; verdict?: boolean }>();
  draftGrade = $derived(
    this.preview?.code === this.answer &&
      (this.preview.verdict === this.verdict ||
        (this.preview.verdict === undefined && this.verdict === true))
      ? this.preview.grade
      : undefined,
  );

  choice = $state("");
  hint = $state(0);
  revealed = $state(false);
  done = $state(false);
  note = $state("");
  traceIndex = $state(0);
  current = $state<Attempt>();
  recall = $state(false);
  failed = $state(false);
  editing = $state(false);
  cardText = $state("");
  pendingDraft = $state<Draft>();
  showReference = $state(false);
  supported = $state(false);
  get hintLimit() { return this.step === 1 ? 1 : 3; }
  choices = $state<string[]>([]);
  draftError = $state(false);

  get unfinished() {
    return !this.done && (!!this.choice || this.answer !== starter(this.step));
  }

  restore(
    events: Attempt[],
    course: Unit[],
    unit: Unit,
    retry: boolean,
    mixed: boolean,
    draft?: Draft,
  ) {
    const restored = restoreAnswer(
      events,
      unit.id,
      this.step,
      unit.checkpoint.cases.length,
      retry,
      draft,
    );
    Object.assign(this, restored);
    if (mixed && draft && !this.recall) {
      this.pendingDraft = draft;
      this.answer = "";
      this.choice = "";
      this.hint = 0;
      this.supported = false;
    }
    if (this.step === 3)
      this.choices = recognitionChoices(course, unit.id, this.choice);
  }

  saveDraft(id: number, latest?: Attempt) {
    if (this.done || this.revealed) return;
    if (
      (this.recall || this.pendingDraft) &&
      !this.choice &&
      this.answer === starter(this.step) &&
      !this.hint &&
      !this.supported
    )
      return;
    const previous =
      !this.recall && latest ? submittedAnswer(latest) : undefined;
    const changed =
      this.answer !== (previous?.answer ?? starter(this.step)) ||
      this.choice !== (previous?.choice ?? "") ||
      this.hint ||
      this.supported ||
      (this.step === 1 && latest && latest.traceIndex !== this.traceIndex);
    if (
      changed &&
      (this.answer.trim() || this.choice || this.hint || this.supported)
    ) {
      storeDraft(id, this.step, {
        answer: this.answer,
        choice: this.choice,
        hint: this.hint,
        supported: this.supported,
        traceIndex: this.traceIndex,
        submission: latest?.time ?? 0,
      });
    } else if (!changed) {
      storeDraft(id, this.step);
    }

    this.draftError = false;
  }
}
