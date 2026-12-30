import { readiness, type RecordData, type Interview } from "../lib/study";
import { api, request } from "../lib/api";
import { schedule, type Attempt, type Unit } from "../lib/model";
import type { SessionState } from "./state";

export class ProgressStore {
  constructor(private readonly shared: SessionState) {}
  remote = $state(false);
  course = $state<Unit[]>([]);
  events = $state<Attempt[]>([]);
  known = $state<number[]>([]);
  records = $state<RecordData[]>([]);
  interviews = $derived(
    this.records.filter((r): r is Interview => "puzzle" in r),
  );
  readinessStats = $derived(readiness(this.interviews, this.shared.now));
  plan = $derived(
    schedule(
      this.course.map((u) => u.id),
      this.events,
      Math.floor(this.shared.now / 1000) * 1000,
      this.known,
    ),
  );
  target = $derived(this.plan.target);
  byId = $derived(Object.fromEntries(this.course.map((u) => [u.id, u])));
  phases = $derived([...new Set(this.course.map((u) => u.phase))]);

  async load() {
    const [course, history] = await Promise.all([api.course(), api.history()]);
    this.course = course;
    this.remote = history.storage === "turso";
    this.applyHistory(history);
  }

  applyHistory(history: Awaited<ReturnType<typeof api.history>>) {
    this.events = history.events;
    this.records = history.study ?? [];
    this.known = history.known ?? [];
  }

  latestFor(id: number, step: number) {
    return this.events.findLast(
      (e) => e.unit === id && e.step === step && e.result !== "note",
    );
  }

  async record(event: Attempt, previous?: Attempt) {
    await api.record(event);
    return this.applyAttempt(event, previous);
  }

  // Assessments returned by the server are already persisted.
  applyAttempt(event: Attempt, previous?: Attempt) {
    const index = previous ? this.events.indexOf(previous) : this.events.length;
    if (index < 0) return;
    this.events[index] = event;
    // Keep the reactive array entry for subsequent identity lookups.
    return this.events[index];
  }
  persist = async (record: RecordData) => {
    await request("study", "PUT", record);
    this.records = [...this.records.filter((r) => r.id !== record.id), record];
  };
  lessonTitle = (id: number) => {
    return this.byId[id]?.title ?? `Concept ${id} (outside this curriculum)`;
  };
  toggleKnown = async (index: number) => {
    if (this.shared.busy) return;
    const mark = !this.known.includes(index);
    this.shared.busy = true;
    try {
      await api.setKnown(index, mark);
      this.known = mark
        ? [...this.known, index]
        : this.known.filter((i) => i !== index);
      this.shared.notice =
        this.byId[index].title +
        (mark
          ? " marked as known. Resume reviews from its lesson in Roadmap."
          : " added back to practice.");
    } catch (e) {
      this.shared.notice = String(e);
    } finally {
      this.shared.busy = false;
    }
  };
}
