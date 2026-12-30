import { loadDraft } from "../lib/answers";
import { Exercise } from "../features/practice/exercise.svelte";
import type { Page } from "../layout/navigation";
import type { ProgressStore } from "./progress.svelte";
import type { SessionState } from "./state";

export class Navigation {
  constructor(
    private readonly shared: SessionState,
    private readonly progress: ProgressStore,
  ) {}
  page = $state<Page>("Today");
  id = $state(0);
  timed = $state(false);
  deadline = $state(0);
  search = $state("");
  exercise = $state.raw(new Exercise(0));
  remaining = $derived(
    Math.max(0, Math.ceil((this.deadline - this.shared.now) / 1000)),
  );
  mixed = $derived(this.page === "Challenge");
  private lessonTabs = new Map<number, Exercise>();
  clearTabs() {
    this.lessonTabs.clear();
  }
  go = (p: Page, i = this.id, s = this.exercise.step, retry = false) => {
    if (this.shared.busy) return false;
    const sameLesson =
      i === this.id &&
      (this.page === "Lessons" || this.page === "Practice") &&
      (p === "Lessons" || p === "Practice");
    if (sameLesson && this.page === p && this.exercise.step === s && !retry)
      return true;

    const active = this.exercise;
    if (!sameLesson || retry) {
      const leaving = sameLesson ? [] : [...this.lessonTabs.values()];
      if (this.page === "Practice" || this.mixed) leaving.push(active);
      if (
        leaving.some((t) => t.editing) &&
        !confirm("Discard unsaved card edits?")
      )
        return false;
      const hasNote = leaving.some((tab) => tab.note.trim());
      const hasDraft = leaving.some(
        (tab) => tab.unfinished && (tab.draftError || this.mixed),
      );
      if (
        (hasNote || hasDraft) &&
        !confirm(
          hasNote && hasDraft
            ? "Discard unfinished answers and unsaved journal notes?"
            : hasNote
              ? "Discard unsaved journal notes?"
              : this.mixed && !this.exercise.draftError
                ? "Leave this challenge? Your answer is saved."
                : "Discard unfinished answers?",
        )
      )
        return false;
    }
    if (!sameLesson) this.lessonTabs.clear();
    else if (this.page === "Practice" && !retry)
      this.lessonTabs.set(this.exercise.step, active);
    const tab = p === "Practice" ? this.lessonTabs.get(s) : undefined;
    if (tab) this.lessonTabs.delete(s);
    this.page = p;
    this.id = i;
    this.shared.notice = "";
    this.deadline = this.timed && p === "Challenge" ? Date.now() + 300000 : 0;
    this.exercise = tab ?? new Exercise(s);
    if (!tab && (p === "Practice" || this.mixed)) {
      let draft;
      try {
        draft = loadDraft(i, s, this.progress.latestFor(i, s)?.time ?? 0);
      } catch {
        this.exercise.draftError = true;
      }
      this.exercise.restore(
        this.progress.events,
        this.progress.course,
        this.progress.byId[i],
        retry,
        this.mixed,
        draft,
      );
    }
    window.scrollTo(0, 0);
    return true;
  };
  challenge = () => {
    const last = this.progress.events.findLast(
      (e) => e.step === 3 && e.result !== "note",
    );
    if (last?.result === "miss" && this.mixed && last.unit === this.id) {
      const contrast = this.progress.course.find(
        (u) => u.title === last.answer.split(" — ")[0],
      )?.id;
      if (
        contrast !== undefined &&
        contrast !== this.id &&
        !this.progress.known.includes(contrast)
      )
        return this.go("Challenge", contrast, 3);
    }
    const pool = this.progress.plan.all
      .map((row) => row[3])
      .filter(
        (s) =>
          !this.progress.known.includes(s.unit) &&
          (s.unit !== this.id || !this.mixed),
      );
    if (!pool.length) return this.go("Today");
    const weak = pool.filter(
      (s) => s.due && (!s.passed || s.due <= this.shared.now),
    );
    const a = weak.length ? weak : pool;
    this.go("Challenge", a[Math.floor(Math.random() * a.length)].unit, 3);
  };
  navigate = (p: Page) => {
    if (
      !this.progress.target &&
      (p === "Lessons" || p === "Practice" || p === "Challenge")
    )
      return this.go("Roadmap");
    if (p === "Challenge") this.challenge();
    else if (p === "Lessons" && this.progress.target)
      this.go(p, this.progress.target.unit, 0);
    else if (p === "Practice" && this.progress.target)
      this.go(p, this.progress.target.unit, this.progress.target.step);
    else this.go(p);
  };
  resume = () => {
    if (!this.progress.target) return;
    this.go(
      this.progress.target.step === 0 && !this.progress.target.due
        ? "Lessons"
        : "Practice",
      this.progress.target.unit,
      this.progress.target.step,
    );
  };
  revise = () => {
    const previous = this.exercise.answer,
      selected = this.exercise.choice;
    if (!this.go(this.page, this.id, this.exercise.step, true)) return;
    this.exercise.answer = previous;
    this.exercise.choice = selected;
    this.exercise.supported = true;
  };
  advance = () => {
    if (this.progress.known.includes(this.id)) this.go("Today");
    else if (this.mixed) this.challenge();
    else if (this.exercise.current?.practiceOnly) this.go("Today");
    else if (this.progress.plan.due.length) {
      if (
        this.progress.target?.unit === this.id &&
        this.lessonTabs.get(this.progress.target.step)?.done
      )
        this.lessonTabs.delete(this.progress.target.step);
      this.resume();
    } else if (this.exercise.step < 4)
      this.go("Practice", this.id, this.exercise.step + 1);
    else this.go("Today");
  };
}
