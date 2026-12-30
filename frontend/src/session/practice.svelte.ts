import { storeDraft } from "../lib/answers";
import { recognitionChoices, py, type Attempt } from "../lib/model";
import type { ProgressStore } from "./progress.svelte";
import type { Navigation } from "./navigation.svelte";
import type { SessionState } from "./state";

export class PracticeSession {
  constructor(
    private readonly shared: SessionState,
    private readonly progress: ProgressStore,
    private readonly navigation: Navigation,
  ) {}

  get exercise() {
    return this.navigation.exercise;
  }
  latest = $derived(
    this.progress.latestFor(this.navigation.id, this.exercise.step),
  );
  unit = $derived(this.progress.byId[this.navigation.id]);
  problem = $derived(
    this.exercise.step >= 3 ? this.unit.variant : this.unit.base,
  );
  traceCase = $derived(this.unit.checkpoint.cases[this.exercise.traceIndex]);
  cardId = $derived(
    [
      this.navigation.id,
      this.exercise.step,
      this.exercise.step === 1 ? this.exercise.traceIndex : 0,
    ].join(":"),
  );
  card = $derived.by(() => {
    const found = this.progress.records.find((r) => r.id === this.cardId);
    if (found && "text" in found) return found.text;
    return (
      this.progress.events.findLast(
        (e) =>
          e !== this.exercise.current &&
          e.unit === this.navigation.id &&
          e.step === this.exercise.step &&
          e.result !== "note" &&
          e.answer.trim() &&
          (this.exercise.step !== 1 ||
            e.traceIndex === this.exercise.traceIndex),
      )?.answer ?? ""
    );
  });
  saveCard = async () => {
    this.shared.busy = true;
    try {
      await this.progress.persist({
        id: this.cardId,
        text: this.exercise.cardText,
      });
      this.exercise.editing = false;
      this.shared.notice = "Card saved.";
    } catch (e) {
      this.shared.notice = String(e);
    } finally {
      this.shared.busy = false;
    }
  };

  saveReview = async (event: Attempt) => {
    this.finishReview(await this.progress.record(event, this.exercise.current));
  };
  reviewed = (event: Attempt) => {
    this.finishReview(this.progress.applyAttempt(event, this.exercise.current));
  };
  private finishReview(saved?: Attempt) {
    if (!saved) return;
    if (this.exercise.current) this.exercise.showReference = true;
    else this.clearDraft();
    this.exercise.current = saved;
    this.exercise.done = this.exercise.revealed = true;
  }
  resumeDraft = () => {
    if (
      !this.exercise.pendingDraft ||
      (this.exercise.step === 1 &&
        !this.unit.checkpoint.cases[this.exercise.pendingDraft.traceIndex])
    )
      return;
    ({
      answer: this.exercise.answer,
      choice: this.exercise.choice,
      hint: this.exercise.hint,
      traceIndex: this.exercise.traceIndex,
    } = this.exercise.pendingDraft);
    this.exercise.supported = true;
    if (this.exercise.step === 3)
      this.exercise.choices = recognitionChoices(
        this.progress.course,
        this.navigation.id,
        this.exercise.choice,
      );
    this.exercise.pendingDraft = undefined;
  };
  reviewNotes = $derived.by(() => {
    if (!this.exercise.done || !this.exercise.current) return [];
    const index = this.progress.events.indexOf(this.exercise.current);
    if (index < 1) return [];
    const previous = this.progress.events
      .slice(0, index)
      .filter((e) => e.unit === this.navigation.id);
    if (
      !previous.some(
        (e) => e.step === this.exercise.step && e.result !== "note",
      )
    )
      return [];
    return previous.filter((e) => e.result === "note").reverse();
  });
  clearDraft = () => {
    try {
      storeDraft(this.navigation.id, this.exercise.step);
    } catch {
      this.exercise.draftError = true;
    }
  };
  autosave() {
    if (this.navigation.page !== "Practice" && !this.navigation.mixed) return;
    try {
      this.exercise.saveDraft(this.navigation.id, this.latest);
    } catch {
      this.exercise.draftError = true;
    }
  }
  log = async (result: Attempt["result"], text = this.exercise.answer) => {
    this.shared.busy = true;
    const event = {
      unit: this.navigation.id,
      step: this.exercise.step,
      time: Date.now(),
      result,
      answer: text,
      ...(this.exercise.draftGrade && result !== "note"
        ? { assessment: this.exercise.draftGrade }
        : {}),
      ...(this.exercise.step === 1 && result !== "note"
        ? { traceIndex: this.exercise.traceIndex }
        : {}),
    };
    try {
      const saved = await this.progress.record(event);
      if (result === "note") {
        this.exercise.note = "";
        this.shared.notice = "Journal entry saved.";
      } else {
        this.clearDraft();
        this.exercise.done = true;
        this.exercise.current = saved;
        this.exercise.revealed = true;
      }
    } catch (e) {
      this.shared.notice = String(e);
    } finally {
      this.shared.busy = false;
    }
  };
  matchesTrace = () => {
    const normal = (s: string) =>
      s.trim().replaceAll("'", '"').replace(/\s+/g, "");
    return normal(this.exercise.answer) === normal(py(this.traceCase.answer));
  };
  grade = (ok: boolean) => {
    return this.log(
      !ok
        ? "miss"
        : this.exercise.supported ||
            this.exercise.hint ||
            (this.navigation.deadline && !this.navigation.remaining)
          ? "help"
          : "pass",
      this.exercise.step === 3
        ? this.exercise.choice + " — " + this.exercise.answer
        : this.exercise.answer,
    );
  };
  submitCode = async () => {
    if (
      this.shared.busy ||
      this.exercise.done ||
      this.exercise.verdict === undefined
    )
      return;
    await this.grade(this.exercise.verdict);
    if (this.exercise.done) this.navigation.advance();
  };
}
