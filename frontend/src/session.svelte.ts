import { onMount } from "svelte";
import { loadDraft, storeDraft } from "./lib/answers";
import { readiness, type RecordData, type Interview } from "./lib/study";
import { api, request } from "./lib/api";
import { runPython, testVerdict } from "./lib/runtime";
import {
  schedule,
  recognitionChoices,
  py,
  type Attempt,
  type Unit,
  isCodingStep,
} from "./lib/model";
import { Exercise } from "./features/practice/exercise.svelte";
import type { Page } from "./layout/navigation";

export class StudySession {
  remote = $state(false);
  course = $state<Unit[]>([]);
  events = $state<Attempt[]>([]);
  known = $state<number[]>([]);
  page = $state<Page>("Today");
  id = $state(0);
  now = $state(Date.now());
  notice = $state("");
  busy = $state(false);
  timed = $state(false);
  deadline = $state(0);
  search = $state("");
  exercise = $state.raw(new Exercise(0));
  records = $state<RecordData[]>([]);
  interviews = $derived(
    this.records.filter((r): r is Interview => "puzzle" in r),
  );
  readinessStats = $derived(readiness(this.interviews, this.now));
  persist = async (record: RecordData) => {
    await request("study", "PUT", record);
    this.records = [...this.records.filter((r) => r.id !== record.id), record];
  };
  cardId = $derived(
    [
      this.id,
      this.exercise.step,
      this.exercise.step === 1 ? this.exercise.traceIndex : 0,
    ].join(":"),
  );
  card = $derived.by(() => {
    const found = this.records.find((r) => r.id === this.cardId);
    if (found && "text" in found) return found.text;
    return (
      this.events.findLast(
        (e) =>
          e !== this.exercise.current &&
          e.unit === this.id &&
          e.step === this.exercise.step &&
          e.result !== "note" &&
          e.answer.trim() &&
          (this.exercise.step !== 1 ||
            e.traceIndex === this.exercise.traceIndex),
      )?.answer ?? ""
    );
  });
  saveCard = async () => {
    this.busy = true;
    try {
      await this.persist({ id: this.cardId, text: this.exercise.cardText });
      this.exercise.editing = false;
      this.notice = "Card saved.";
    } catch (e) {
      this.notice = String(e);
    } finally {
      this.busy = false;
    }
  };
  saveReview = async (event: Attempt) => {
    await api.record(event);
    this.reviewed(event);
  };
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
        this.course,
        this.id,
        this.exercise.choice,
      );
    this.exercise.pendingDraft = undefined;
  };
  reviewNotes = $derived.by(() => {
    if (!this.exercise.done || !this.exercise.current) return [];
    const index = this.events.indexOf(this.exercise.current);
    if (index < 1) return [];
    const previous = this.events
      .slice(0, index)
      .filter((e) => e.unit === this.id);
    if (
      !previous.some(
        (e) => e.step === this.exercise.step && e.result !== "note",
      )
    )
      return [];
    return previous.filter((e) => e.result === "note").reverse();
  });
  reviewed = (event: Attempt) => {
    if (this.exercise.current) {
      const index = this.events.indexOf(this.exercise.current);
      if (index >= 0) this.events[index] = event;
      this.exercise.showReference = true;
    } else {
      this.events.push(event);
      this.clearDraft();
    }
    this.exercise.current = this.events.findLast(
      (e) =>
        e.time === event.time &&
        e.unit === this.id &&
        e.step === this.exercise.step &&
        e.result !== "note",
    );
    this.exercise.done = this.exercise.revealed = true;
  };
  revise = () => {
    const previous = this.exercise.answer,
      selected = this.exercise.choice;
    if (!this.go(this.page, this.id, this.exercise.step, true)) return;
    this.exercise.answer = previous;
    this.exercise.choice = selected;
    this.exercise.supported = true;
  };
  frame = $state<HTMLIFrameElement>()!;
  plan = $derived(
    schedule(
      this.course.map((u) => u.id),
      this.events,
      Math.floor(this.now / 1000) * 1000,
      this.known,
    ),
  );
  target = $derived(this.plan.target);
  byId = $derived(Object.fromEntries(this.course.map((u) => [u.id, u])));
  phases = $derived([...new Set(this.course.map((u) => u.phase))]);
  unit = $derived(this.byId[this.id]);
  problem = $derived(
    this.exercise.step >= 3 ? this.unit.variant : this.unit.base,
  );
  traceCase = $derived(this.unit.checkpoint.cases[this.exercise.traceIndex]);
  remaining = $derived(
    Math.max(0, Math.ceil((this.deadline - this.now) / 1000)),
  );
  mixed = $derived(this.page === "Challenge");
  lessonTitle = (id: number) => {
    return this.byId[id]?.title ?? `Concept ${id} (outside this curriculum)`;
  };
  toggleKnown = async (index: number) => {
    if (this.busy) return;
    const mark = !this.known.includes(index);
    this.busy = true;
    try {
      await api.setKnown(index, mark);
      this.known = mark
        ? [...this.known, index]
        : this.known.filter((i) => i !== index);
      this.notice =
        this.byId[index].title +
        (mark
          ? " marked as known. Resume reviews from its lesson in Roadmap."
          : " added back to practice.");
    } catch (e) {
      this.notice = String(e);
    } finally {
      this.busy = false;
    }
  };

  latest = $derived(
    this.events.findLast(
      (e) =>
        e.unit === this.id &&
        e.step === this.exercise.step &&
        e.result !== "note",
    ),
  );
  clearDraft = () => {
    try {
      storeDraft(this.id, this.exercise.step);
    } catch {
      this.exercise.draftError = true;
    }
  };
  private lessonTabs = new Map<number, Exercise>();

  go = (p: Page, i = this.id, s = this.exercise.step, retry = false) => {
    if (this.busy) return false;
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
    this.notice = "";
    this.deadline = this.timed && p === "Challenge" ? Date.now() + 300000 : 0;
    this.exercise = tab ?? new Exercise(s);
    if (!tab && (p === "Practice" || this.mixed)) {
      let draft;
      try {
        draft = loadDraft(i, s, this.latest?.time ?? 0);
      } catch {
        this.exercise.draftError = true;
      }
      this.exercise.restore(
        this.events,
        this.course,
        this.unit,
        retry,
        this.mixed,
        draft,
      );
    }
    window.scrollTo(0, 0);
    return true;
  };
  challenge = () => {
    const last = this.events.findLast(
      (e) => e.step === 3 && e.result !== "note",
    );
    if (last?.result === "miss" && this.mixed && last.unit === this.id) {
      const contrast = this.course.find(
        (u) => u.title === last.answer.split(" — ")[0],
      )?.id;
      if (
        contrast !== undefined &&
        contrast !== this.id &&
        !this.known.includes(contrast)
      )
        return this.go("Challenge", contrast, 3);
    }
    const pool = this.plan.all
      .map((row) => row[3])
      .filter(
        (s) =>
          !this.known.includes(s.unit) && (s.unit !== this.id || !this.mixed),
      );
    if (!pool.length) return this.go("Today");
    const weak = pool.filter((s) => s.due && (!s.passed || s.due <= this.now));
    const a = weak.length ? weak : pool;
    this.go("Challenge", a[Math.floor(Math.random() * a.length)].unit, 3);
  };
  navigate = (p: Page) => {
    if (
      !this.target &&
      (p === "Lessons" || p === "Practice" || p === "Challenge")
    )
      return this.go("Roadmap");
    if (p === "Challenge") this.challenge();
    else if (p === "Lessons" && this.target) this.go(p, this.target.unit, 0);
    else if (p === "Practice" && this.target)
      this.go(p, this.target.unit, this.target.step);
    else this.go(p);
  };
  resume = () => {
    if (!this.target) return;
    this.go(
      this.target.step === 0 && !this.target.due ? "Lessons" : "Practice",
      this.target.unit,
      this.target.step,
    );
  };
  log = async (result: Attempt["result"], text = this.exercise.answer) => {
    this.busy = true;
    const event = {
      unit: this.id,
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
      await api.record(event);
      this.events.push(event);
      if (result === "note") {
        this.exercise.note = "";
        this.notice = "Journal entry saved.";
      } else {
        this.clearDraft();
        this.exercise.done = true;
        this.exercise.current = this.events[this.events.length - 1];
        this.exercise.revealed = true;
      }
    } catch (e) {
      this.notice = String(e);
    } finally {
      this.busy = false;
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
            (this.deadline && !this.remaining)
          ? "help"
          : "pass",
      this.exercise.step === 3
        ? this.exercise.choice + " — " + this.exercise.answer
        : this.exercise.answer,
    );
  };
  historyCode = $state<Record<number, string>>({});
  openSubmission = async (e: Attempt, index: number) => {
    if (
      e.result === "note" ||
      !isCodingStep(e.step) ||
      index in this.historyCode
    )
      return;
    try {
      const result = await api.format(e.answer);
      this.historyCode[index] = result.code ?? e.answer;
    } catch {
      this.notice = "Unable to format this submission. Reopen it to retry.";
    }
  };
  formatDraft = async () => {
    const original = this.exercise.answer;
    this.busy = true;
    this.notice = "";
    try {
      const result = await api.format(original);
      if (original !== this.exercise.answer) return false;
      if (result.code === null)
        this.notice =
          "Ruff could not parse this draft. Your code is unchanged.";
      else this.exercise.answer = result.code;
      return true;
    } catch {
      this.notice =
        "Ruff is unavailable. Check that the local Python dependencies are installed.";
      return false;
    } finally {
      this.busy = false;
    }
  };
  run = async () => {
    if (!(await this.formatDraft())) return;
    this.busy = true;
    this.exercise.report = undefined;
    try {
      this.exercise.report = await runPython(
        this.frame,
        this.exercise.answer,
        $state.snapshot(this.problem.tests),
      );
      if (testVerdict(this.exercise.report) === false) {
        this.exercise.failed = true;
        this.exercise.supported = true;
      }
    } finally {
      this.busy = false;
    }
  };
  advance = () => {
    if (this.known.includes(this.id)) this.go("Today");
    else if (this.mixed) this.challenge();
    else if (this.exercise.current?.practiceOnly) this.go("Today");
    else if (this.plan.due.length) {
      if (
        this.target?.unit === this.id &&
        this.lessonTabs.get(this.target.step)?.done
      )
        this.lessonTabs.delete(this.target.step);
      this.resume();
    } else if (this.exercise.step < 4)
      this.go("Practice", this.id, this.exercise.step + 1);
    else this.go("Today");
  };
  submitCode = async () => {
    if (this.busy || this.exercise.done || this.exercise.verdict === undefined)
      return;
    await this.grade(this.exercise.verdict);
    if (this.exercise.done) this.advance();
  };
  backupTask = $state("");
  download = async () => {
    let backup = {
      version: 2,
      events: this.events,
      known: this.known,
      study: this.records,
    };
    if (this.remote) {
      this.backupTask = "Exporting…";
      try {
        const latest = await api.history();
        backup = {
          version: 2,
          study: latest.study ?? [],
          events: latest.events,
          known: latest.known ?? [],
        };
      } catch (e) {
        this.notice = String(e);
        return;
      } finally {
        this.backupTask = "";
      }
    }
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(backup)], {
        type: "application/json",
      }),
    );
    a.download = "dsa-coach.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  restore = async (file?: File) => {
    const prompt = this.remote
      ? "Replace all shared history in Turso with this backup? This affects every connected device."
      : "Replace all local history with this backup?";
    if (!file || !confirm(prompt)) return;
    this.backupTask = "Restoring…";
    try {
      await api.restore(JSON.parse(await file.text()));
      const history = await api.history();
      this.events = history.events;
      this.records = history.study ?? [];
      this.lessonTabs.clear();
      this.known = history.known ?? [];
      this.historyCode = {};
      this.notice = "Backup restored.";
    } catch (e) {
      this.notice = String(e);
    } finally {
      this.backupTask = "";
    }
  };
  mount() {
    onMount(() => {
      Promise.all([api.course(), api.history()])
        .then(([c, h]) => {
          this.remote = h.storage === "turso";
          this.course = c;
          this.id = c[0].id;
          this.events = h.events;
          this.records = h.study ?? [];
          this.known = h.known ?? [];
        })
        .catch((e) => (this.notice = String(e)));
      const t = setInterval(() => (this.now = Date.now()), 1000);
      return () => clearInterval(t);
    });
    $effect(() => {
      if (this.page !== "Practice" && !this.mixed) return;
      try {
        this.exercise.saveDraft(this.id, this.latest);
      } catch {
        this.exercise.draftError = true;
      }
    });
  }
}
