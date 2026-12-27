<script lang="ts">
  import {
    House,
    Map as MapIcon,
    BookOpen,
    CodeXml,
    Trophy,
    ChartColumn,
    MessagesSquare,
    Check,
    Circle,
    RefreshCw,
    Star,
    ChevronRight,
    ArrowRight,
  } from "@lucide/svelte";
  import { onMount } from "svelte";
  import Shortcuts from "./Shortcuts.svelte";
  import ChatGPT from "./ChatGPT.svelte";
  import StorageStatus from "./StorageStatus.svelte";
  import { commands, destinations } from "./shortcuts";
  import Assess from "./Assess.svelte";
  import Feedback from "./Feedback.svelte";
  import Editor from "./Editor.svelte";
  import {
    loadDraft,
    storeDraft,
    submittedAnswer,
    restoreAnswer,
    starter,
  } from "./answers";
  import Concept from "./Concept.svelte";
  import Recall from "./Recall.svelte";
  import InterviewRoom from "./InterviewRoom.svelte";
  import { readiness, success, type RecordData, type Interview } from "./study";
  import { api, request } from "./api";
  import {
    runPython,
    runnerOrigin,
    testVerdict,
    type TestReport,
  } from "./runtime";
  import ReviewCalendar from "./ReviewCalendar.svelte";
  import Trace from "./Trace.svelte";
  import {
    schedule,
    recognitionChoices,
    py,
    steps,
    skills,
    day,
    type Attempt,
    type CodeGrade,
    type Unit,
    type Problem,
  } from "./model";
  const trail = new URL("./trail.svg", import.meta.url).href;
  const nav = [
    "Today",
    "Roadmap",
    "Lessons",
    "Practice",
    "Challenge",
    "Progress",
    "Interview",
  ];
  const icons = [
    House,
    MapIcon,
    BookOpen,
    CodeXml,
    Trophy,
    ChartColumn,
    MessagesSquare,
  ];

  let remote = $state(false);
  let course = $state<Unit[]>([]),
    events = $state<Attempt[]>([]),
    known = $state<number[]>([]),
    page = $state(0),
    id = $state(0),
    step = $state(0);
  let now = $state(Date.now()),
    notice = $state(""),
    answer = $state(""),
    choice = $state(""),
    hint = $state(0),
    revealed = $state(false),
    done = $state(false),
    busy = $state(false),
    timed = $state(false),
    deadline = $state(0),
    search = $state(""),
    note = $state(""),
    serial = $state(0),
    saved = $state(""),
    traceIndex = $state(0);
  let current = $state<Attempt>();
  let records = $state<RecordData[]>([]);
  const interviews = $derived(
    records.filter((r): r is Interview => "puzzle" in r),
  );
  const readinessStats = $derived(readiness(interviews, now));
  async function persist(record: RecordData) {
    await request("study", "PUT", record);
    records = [...records.filter((r) => r.id !== record.id), record];
  }
  let recall = $state(false),
    failed = $state(false),
    editing = $state(false),
    cardText = $state("");
  let pendingDraft = $state<ReturnType<typeof loadDraft>>();
  const cardId = $derived([id, step, step === 1 ? traceIndex : 0].join(":"));
  const card = $derived.by(() => {
    const found = records.find((r) => r.id === cardId);
    if (found && "text" in found) return found.text;
    return (
      events.findLast(
        (e) =>
          e !== current &&
          e.unit === id &&
          e.step === step &&
          e.result !== "note" &&
          e.answer.trim() &&
          (step !== 1 || e.traceIndex === traceIndex),
      )?.answer ?? ""
    );
  });
  async function saveCard() {
    busy = true;
    try {
      await persist({ id: cardId, text: cardText });
      editing = false;
      notice = "Card saved.";
    } catch (e) {
      notice = String(e);
    } finally {
      busy = false;
    }
  }
  async function saveReview(event: Attempt) {
    await api.record(event);
    reviewed(event);
  }
  function resumeDraft() {
    if (
      !pendingDraft ||
      (step === 1 && !unit.checkpoint.cases[pendingDraft.traceIndex])
    )
      return;
    ({ answer, choice, hint, supported, traceIndex } = pendingDraft);
    supported = true;
    if (step === 3) choices = recognitionChoices(course, id, choice);
    pendingDraft = undefined;
  }
  const reviewNotes = $derived.by(() => {
    if (!done || !current) return [];
    const index = events.indexOf(current);
    if (index < 1) return [];
    const previous = events.slice(0, index).filter((e) => e.unit === id);
    if (!previous.some((e) => e.step === step && e.result !== "note"))
      return [];
    return previous.filter((e) => e.result === "note").reverse();
  });
  let showReference = $state(false);
  let supported = $state(false);
  let weaknesses = $derived.by(() => {
    const counts = new Map<string, number>();
    for (const e of events) {
      const w = e.assessment?.weakness;
      if (w && w !== "none") counts.set(w, (counts.get(w) ?? 0) + 1);
    }
    return [...counts].sort((a, b) => b[1] - a[1]);
  });
  function reviewed(event: Attempt) {
    if (current) {
      const index = events.indexOf(current);
      if (index >= 0) events[index] = event;
      showReference = true;
    } else {
      events.push(event);
      clearDraft();
    }
    current = events.findLast(
      (e) =>
        e.time === event.time &&
        e.unit === id &&
        e.step === step &&
        e.result !== "note",
    );
    saved = event.result;
    done = revealed = true;
  }
  function revise() {
    const previous = answer,
      selected = choice;
    if (!go(page, id, step, true)) return;
    answer = previous;
    choice = selected;
    supported = true;
  }
  let report = $state<TestReport>();
  let tested = $derived(report?.code === answer ? report : undefined);
  let verdict = $derived(testVerdict(tested));
  let preview = $state<{ code: string; grade: CodeGrade; verdict?: boolean }>();
  let draftGrade = $derived(
    preview?.code === answer &&
      (preview.verdict === verdict ||
        (preview.verdict === undefined && verdict === true))
      ? preview.grade
      : undefined,
  );
  let frame = $state<HTMLIFrameElement>()!;
  let plan = $derived(
    schedule(
      course.map((u) => u.id),
      events,
      Math.floor(now / 1000) * 1000,
      known,
    ),
  );
  let target = $derived(plan.target);
  const byId = $derived(Object.fromEntries(course.map((u) => [u.id, u])));
  const position = $derived(course.findIndex((u) => u.id === id));
  let unit = $derived(byId[id]),
    problem = $derived(step >= 3 ? unit.variant : unit.base),
    traceCase = $derived(unit.checkpoint.cases[traceIndex]),
    hintLimit = $derived(step === 1 ? 1 : 3);
  let finished = $derived(plan.all.flat().filter((s) => s.passed).length);
  let today = $derived(
    events.filter(
      (e) =>
        e.result !== "note" &&
        new Date(e.time).toDateString() === new Date(now).toDateString(),
    ),
  );
  let phases = $derived([...new Set(course.map((u) => u.phase))]);
  let remaining = $derived(Math.max(0, Math.ceil((deadline - now) / 1000)));
  let mixed = $derived(page === 4);
  function lessonTitle(id: number) {
    return byId[id]?.title ?? `Concept ${id} (outside this curriculum)`;
  }
  let filter = $derived(
    events
      .filter((e) =>
        (lessonTitle(e.unit) + e.answer + e.result)
          .toLowerCase()
          .includes(search.toLowerCase()),
      )
      .reverse(),
  );
  let confusions = $derived.by(() => {
    const counts = new Map<string, number>();
    for (const e of events)
      if (
        e.step === 3 &&
        e.answer.includes(" — ") &&
        e.result === "miss" &&
        e.answer.split(" — ")[0] !== lessonTitle(e.unit)
      ) {
        const label =
          lessonTitle(e.unit) + " mistaken for " + e.answer.split(" — ")[0];
        counts.set(label, (counts.get(label) ?? 0) + 1);
      }
    return [...counts].sort((a, b) => b[1] - a[1]);
  });
  let choices = $state<string[]>([]);
  async function toggleKnown(index: number) {
    if (busy) return;
    const mark = !known.includes(index);
    busy = true;
    try {
      await api.setKnown(index, mark);
      known = mark ? [...known, index] : known.filter((i) => i !== index);
      notice =
        byId[index].title +
        (mark
          ? " marked as known. Resume reviews from its lesson in Roadmap."
          : " added back to practice.");
    } catch (e) {
      notice = String(e);
    } finally {
      busy = false;
    }
  }
  onMount(() => {
    Promise.all([api.course(), api.history()])
      .then(([c, h]) => {
        remote = h.storage === "turso";
        course = c;
        id = c[0].id;
        events = h.events;
        records = h.study ?? [];
        known = h.known ?? [];
      })
      .catch((e) => (notice = String(e)));
    const t = setInterval(() => (now = Date.now()), 1000);
    return () => clearInterval(t);
  });
  let draftError = $state(false);
  let historyReview = $state<Attempt>();
  const latest = $derived(
    events.findLast(
      (e) => e.unit === id && e.step === step && e.result !== "note",
    ),
  );

  function clearDraft() {
    try {
      storeDraft(id, step);
    } catch {
      draftError = true;
    }
  }

  $effect(() => {
    if ((page !== 3 && !mixed) || done || revealed) return;
    if (
      (recall || pendingDraft) &&
      !choice &&
      answer === starter(step) &&
      !hint &&
      !supported
    )
      return;
    const previous = !recall && latest ? submittedAnswer(latest) : undefined;
    const changed =
      answer !== (previous?.answer ?? starter(step)) ||
      choice !== (previous?.choice ?? "") ||
      hint ||
      supported ||
      (step === 1 && latest && latest.traceIndex !== traceIndex);
    try {
      if (changed && (answer.trim() || choice || hint || supported)) {
        storeDraft(id, step, {
          answer,
          choice,
          hint,
          supported,
          traceIndex,
          submission: latest?.time ?? 0,
        });
      } else if (!changed) {
        storeDraft(id, step);
      }
      draftError = false;
    } catch {
      draftError = true;
    }
  });

  function exerciseState() {
    return {
      answer,
      choice,
      choices,
      hint,
      revealed,
      done,
      current,
      report,
      preview,
      saved,
      supported,
      showReference,
      traceIndex,
      note,
      recall,
      failed,
      pendingDraft,
      editing,
      cardText,
      unfinished: !done && (!!choice || answer !== starter(step)),
    };
  }
  // The active tab lives in Svelte state. Keep only inactive tabs here.
  const lessonTabs = new Map<number, ReturnType<typeof exerciseState>>();

  function go(p: number, i = id, s = step, retry = false) {
    if (busy) return false;
    const sameLesson =
      i === id && (page === 2 || page === 3) && (p === 2 || p === 3);
    if (sameLesson && page === p && step === s && !retry) return true;

    const active = exerciseState();
    if (!sameLesson || retry) {
      const leaving = sameLesson ? [] : [...lessonTabs.values()];
      if (page === 3 || mixed) leaving.push(active);
      if (
        leaving.some((t) => t.editing) &&
        !confirm("Discard unsaved card edits?")
      )
        return false;
      const hasNote = leaving.some((tab) => tab.note.trim());
      const hasDraft =
        (draftError || mixed) && leaving.some((tab) => tab.unfinished);
      if (
        (hasNote || hasDraft) &&
        !confirm(
          hasNote && hasDraft
            ? "Discard unfinished answers and unsaved journal notes?"
            : hasNote
              ? "Discard unsaved journal notes?"
              : mixed && !draftError
                ? "Leave this challenge? Your answer is saved."
                : "Discard unfinished answers?",
        )
      )
        return false;
    }
    if (!sameLesson) lessonTabs.clear();
    else if (page === 3 && !retry) lessonTabs.set(step, active);
    const tab = p === 3 ? lessonTabs.get(s) : undefined;
    if (tab) lessonTabs.delete(s);
    historyReview = undefined;
    page = p;
    recall = tab?.recall ?? false;
    failed = tab?.failed ?? false;
    editing = tab?.editing ?? false;
    cardText = tab?.cardText ?? "";
    pendingDraft = tab?.pendingDraft;
    id = i;
    step = s;
    serial++;
    notice = "";
    deadline = timed && p === 4 ? Date.now() + 300000 : 0;
    current = tab?.current;
    showReference = tab?.showReference ?? false;
    supported = tab?.supported ?? false;
    answer = tab?.answer ?? starter(s);
    hint = tab?.hint ?? 0;
    choice = tab?.choice ?? "";
    revealed = tab?.revealed ?? false;
    done = tab?.done ?? false;
    report = tab?.report;
    preview = tab?.preview;
    saved = tab?.saved ?? "";
    note = tab?.note ?? "";
    if (tab) {
      choices = tab.choices;
      traceIndex = tab.traceIndex;
    } else if (p === 3 || p === 4) {
      let draft;
      try {
        draft = loadDraft(i, s, latest?.time ?? 0);
      } catch {
        draftError = true;
      }
      ({ answer, choice, hint, supported, traceIndex, recall, pendingDraft } =
        restoreAnswer(
          events,
          i,
          s,
          byId[i].checkpoint.cases.length,
          retry,
          draft,
        ));
      if (p === 4 && draft && !recall) {
        pendingDraft = draft;
        answer = "";
        choice = "";
        hint = 0;
        supported = false;
      }
      choices = s === 3 ? recognitionChoices(course, i, choice) : [];
    }
    window.scrollTo(0, 0);
    return true;
  }
  function challenge() {
    const last = events.findLast((e) => e.step === 3 && e.result !== "note");
    if (last?.result === "miss" && mixed && last.unit === id) {
      const contrast = course.find(
        (u) => u.title === last.answer.split(" — ")[0],
      )?.id;
      if (
        contrast !== undefined &&
        contrast !== id &&
        !known.includes(contrast)
      )
        return go(4, contrast, 3);
    }
    const pool = plan.all
      .map((row) => row[3])
      .filter((s) => !known.includes(s.unit) && (s.unit !== id || !mixed));
    if (!pool.length) return go(0);
    const weak = pool.filter((s) => s.due && (!s.passed || s.due <= now));
    const a = weak.length ? weak : pool;
    go(4, a[Math.floor(Math.random() * a.length)].unit, 3);
  }
  function navigate(p: number) {
    if (!target && (p === 2 || p === 3 || p === 4)) return go(1);
    if (p === 4) challenge();
    else if (p === 2 && target) go(p, target.unit, 0);
    else if (p === 3 && target) go(p, target.unit, target.step);
    else go(p);
  }
  function resume() {
    if (!target) return;
    go(target.step === 0 && !target.due ? 2 : 3, target.unit, target.step);
  }
  async function log(result: Attempt["result"], text = answer) {
    busy = true;
    const event = {
      unit: id,
      step,
      time: Date.now(),
      result,
      answer: text,
      ...(draftGrade && result !== "note" ? { assessment: draftGrade } : {}),
      ...(step === 1 && result !== "note" ? { traceIndex } : {}),
    };
    try {
      await api.record(event);
      events.push(event);
      if (result === "note") {
        note = "";
        notice = "Journal entry saved.";
      } else {
        clearDraft();
        done = true;
        current = events[events.length - 1];
        saved = result;
        revealed = true;
      }
    } catch (e) {
      notice = String(e);
    } finally {
      busy = false;
    }
  }
  function matchesTrace() {
    const normal = (s: string) =>
      s.trim().replaceAll("'", '"').replace(/\s+/g, "");
    return normal(answer) === normal(py(traceCase.answer));
  }
  function grade(ok: boolean) {
    return log(
      !ok
        ? "miss"
        : supported || hint || (deadline && !remaining)
          ? "help"
          : "pass",
      step === 3 ? choice + " — " + answer : answer,
    );
  }
  let historyCode = $state<Record<number, string>>({});
  function canGrade(event: Attempt) {
    if (event.result === "note" || !event.answer.trim() || event.practiceOnly)
      return false;
    if (event.step === 1 && event.traceIndex === undefined) return false;
    if (!event.assessment) return true;
    if (event.step === 2 || event.step === 4)
      return !("improved_code" in event.assessment);
    return event.step === 1 && !("score" in event.assessment);
  }
  async function openSubmission(e: Attempt, index: number) {
    if (e.result === "note" || ![2, 4].includes(e.step) || index in historyCode)
      return;
    try {
      const result = await api.format(e.answer);
      historyCode[index] = result.code ?? e.answer;
    } catch {
      notice = "Unable to format this submission. Reopen it to retry.";
    }
  }
  async function formatDraft() {
    const original = answer;
    busy = true;
    notice = "";
    try {
      const result = await api.format(original);
      if (original !== answer) return false;
      if (result.code === null)
        notice = "Ruff could not parse this draft. Your code is unchanged.";
      else answer = result.code;
      return true;
    } catch {
      notice =
        "Ruff is unavailable. Check that the local Python dependencies are installed.";
      return false;
    } finally {
      busy = false;
    }
  }
  async function run() {
    if (!(await formatDraft())) return;
    busy = true;
    report = undefined;
    try {
      report = await runPython(frame, answer, $state.snapshot(problem.tests));
      if (testVerdict(report) === false) {
        failed = true;
        supported = true;
      }
    } finally {
      busy = false;
    }
  }
  function advance() {
    if (known.includes(id)) go(0);
    else if (mixed) challenge();
    else if (current?.practiceOnly) go(0);
    else if (plan.due.length) {
      if (target?.unit === id && lessonTabs.get(target.step)?.done)
        lessonTabs.delete(target.step);
      resume();
    } else if (step < 4) go(3, id, step + 1);
    else go(0);
  }
  async function submitCode() {
    if (busy || done || verdict === undefined) return;
    await grade(verdict);
    if (done) advance();
  }
  function forSkill(skill: string) {
    return events.filter(
      (e) => e.result !== "note" && !e.practiceOnly && skills[e.step] === skill,
    );
  }
  let backupTask = $state("");
  async function download() {
    let backup = { version: 2, events, known, study: records };
    if (remote) {
      backupTask = "Exporting…";
      try {
        const latest = await api.history();
        backup = {
          version: 2,
          study: latest.study ?? [],
          events: latest.events,
          known: latest.known ?? [],
        };
      } catch (e) {
        notice = String(e);
        return;
      } finally {
        backupTask = "";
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
  }
  async function restore(file?: File) {
    const prompt = remote
      ? "Replace all shared history in Turso with this backup? This affects every connected device."
      : "Replace all local history with this backup?";
    if (!file || !confirm(prompt)) return;
    backupTask = "Restoring…";
    try {
      await api.restore(JSON.parse(await file.text()));
      const history = await api.history();
      events = history.events;
      records = history.study ?? [];
      lessonTabs.clear();
      known = history.known ?? [];
      historyCode = {};
      notice = "Backup restored.";
    } catch (e) {
      notice = String(e);
    } finally {
      backupTask = "";
    }
  }
</script>

{#snippet knownButton(index: number)}
  <button
    disabled={busy}
    onclick={() => toggleKnown(index)}
    title={known.includes(index)
      ? "Include this concept in practice again"
      : "Skip all exercises for this concept in scheduled practice and challenges"}
  >
    {known.includes(index) ? "Resume reviews" : "Mark as known"}
  </button>
{/snippet}

{#snippet examples(task: Problem)}
  <div class="test-examples">
    <strong>Worked examples</strong>
    {#each task.tests.slice(0, 3) as [, expected], i}
      <div class="worked-case">
        <pre>{task.calls[i]} → {py(expected)}</pre>
        {#if task.exampleNotes?.[i]}<p>{task.exampleNotes[i]}</p>{/if}
      </div>
    {/each}
  </div>
{/snippet}

<iframe
  hidden
  title="Local Python runtime"
  src={runnerOrigin + "/frame.html"}
  bind:this={frame}
></iframe>
<div class="topbar">
  <div class="brand">
    <svg viewBox="0 0 40 40" width="38" aria-hidden="true">
      <rect width="40" height="40" rx="12" fill="#21644f" /><path
        d="M8 28 18 10l5 9 3-5 7 14H8"
        stroke="white"
        stroke-width="2.5"
        stroke-linejoin="round"
        fill="none"
      /><circle cx="30" cy="8" r="3" fill="#ffc568" />
    </svg><span>DSA Coach</span>
  </div>
  {#if busy || backupTask || (!course.length && !notice)}
    <div class="loading-rail" aria-hidden="true"></div>
  {/if}
  <Shortcuts {nav} />
  <ChatGPT />
</div>
<aside>
  <nav aria-label="Main">
    {#each icons as Icon, i}
      <button
        class={{ active: page === i }}
        aria-current={page === i ? "page" : undefined}
        disabled={busy || !course.length}
        data-key={"go-" + destinations[i]}
        onclick={() => navigate(i)}
      >
        <Icon size={20} strokeWidth={1.85} aria-hidden="true" />
        {nav[i]}<kbd aria-hidden="true">G {destinations[i].toUpperCase()}</kbd>
      </button>
    {/each}
  </nav>
  <footer>
    {#if course.length}
      <StorageStatus {remote} />
    {/if}
  </footer>
</aside>
<main>
  {#if notice}<p role="alert">{notice}</p>{/if}
  {#if !course.length}
    {#if notice}
      <h2>Couldn’t open your workspace</h2>
      <p>Check that DSA Coach is running and can access your progress.</p>
      <button onclick={() => window.location.reload()}>Try again</button>
    {:else}
      <h2>
        <span class="spinner" aria-hidden="true"></span>Opening your workspace…
      </h2>
    {/if}
  {:else if page === 0}
    <header>
      <h1>{nav[page]}</h1>
      <span>
        {new Date(now).toLocaleDateString(undefined, {
          weekday: "long",
          day: "numeric",
          month: "long",
        })}
      </span>
    </header>
    <section class="hero">
      <img src={trail} alt="" />
      {#if target}
        <small>
          {plan.due.length ? "DUE FOR REVIEW" : "YOUR NEXT SESSION"}
        </small>
        <h2>
          {target.step === 3 ? "Mystery pattern" : byId[target.unit].title}
        </h2>
        <p>
          {target.step === 3 ? "Mixed practice" : byId[target.unit].phase} · {steps[
            target.step
          ]} · 20–30 min
        </p>
        <button class="primary" data-key="resume" onclick={resume}>
          {events.length ? "Continue session" : "Start session"}
          <ArrowRight size={16} aria-hidden="true" />
          <kbd aria-hidden="true">Enter</kbd>
        </button>
        {#if target.step !== 3}{@render knownButton(target.unit)}{/if}
      {:else}
        <h2>All concepts marked as known</h2>
        <p>Open a lesson in Roadmap to resume reviews.</p>
        <button class="primary" onclick={() => go(1)}>View roadmap →</button>
      {/if}
    </section>
    {#if readinessStats.due.length}<section>
        <h2>Interview follow-up</h2>
        <p>{readinessStats.due.length} topics ready for a fresh problem.</p>
        <button onclick={() => go(6)}>Open interview practice</button>
      </section>{/if}
    <div class="metrics">
      {#each [{ Icon: Check, count: today.length, label: "Attempts today" }, { Icon: RefreshCw, count: plan.due.length, label: "Reviews due" }, { Icon: Star, count: plan.mastered, label: "Concepts mastered" }] as { Icon, count, label }, i}
        <button
          onclick={() =>
            i === 1 && plan.due.length && target
              ? go(3, target.unit, target.step)
              : go(5)}
        >
          <span class={"badge c" + i}>
            <Icon size={24} aria-hidden="true" />
          </span>
          <div><strong>{count}</strong>{label}</div>
        </button>
      {/each}
    </div>
    {#if target}
      <header>
        <h2>Session plan</h2>
        <button class="link" onclick={() => go(1)}>View roadmap →</button>
      </header>
      <section class="rows">
        {#each steps as name, i}
          <button onclick={() => target && go(i === 0 ? 2 : 3, target.unit, i)}>
            <b class={plan.byId[target.unit][i].passed ? "check" : ""}>
              {#if plan.byId[target.unit][i].passed}<Check
                  size={17}
                  strokeWidth={2.6}
                  aria-label="Completed"
                />{:else}{i + 1}{/if}
            </b>
            <div>
              {name}
              <p>
                {[
                  "Study the idea and explain it in your own words",
                  "Trace how the algorithm changes state",
                  "Write the algorithm from memory",
                  "Pick an approach from an unlabelled question",
                  "Apply the idea to a different problem",
                ][i]}
              </p>
            </div>
            <span>{[4, 3, 8, 3, 10][i]} min</span><ChevronRight
              size={17}
              aria-hidden="true"
            />
          </button>
        {/each}
      </section>
    {/if}
  {:else if page === 1}
    <h1>{nav[page]}</h1>
    <p>
      <strong>
        {finished} of {course.length * steps.length} exercises passed independently.
      </strong>
      A check means your latest attempt at that exercise was an independent pass.
      {#if known.length}Known concepts skip scheduled reviews and keep their
        results.{/if}
    </p>
    <progress
      aria-label="Exercises passed independently"
      max={course.length * steps.length}
      value={finished}
    ></progress>
    {#each phases as phase, j}
      <h2 class="phase"><small>Phase {j + 1}</small>{phase}</h2>
      <section class="rows roadmap">
        {#each course as u}{#if u.phase === phase}
            <button onclick={() => go(2, u.id, 0)}>
              <Concept id={u.id} />
              <div class="concept">
                <div>{u.title}{known.includes(u.id) ? " · Known" : ""}</div>
                <div class="exercises">
                  {#each steps as name, index}
                    <em class={{ passed: plan.byId[u.id][index].passed }}>
                      {#if plan.byId[u.id][index].passed}
                        <Check size={14} aria-hidden="true" />
                      {:else}
                        <Circle size={11} aria-hidden="true" />
                      {/if}
                      {name}
                    </em>
                  {/each}
                </div>
              </div>
              <span>
                {plan.byId[u.id].filter((s) => s.passed).length} of {steps.length}
                exercises passed <ChevronRight size={16} aria-hidden="true" />
              </span>
            </button>
          {/if}{/each}
      </section>
    {/each}
  {:else if page === 2}
    <header>
      <small>
        PHASE {phases.indexOf(unit.phase) + 1} · {unit.phase}
      </small><button onclick={() => go(1)}>All topics</button>
    </header>
    <header>
      <h1><Concept {id} />{unit.title}</h1>
      {@render knownButton(id)}
    </header>
    {#if unit.prerequisite !== null}<p>
        Suggested preparation · {byId[unit.prerequisite].title}
      </p>{/if}
    <section>
      <p>{unit.lesson}</p>
      <strong>{unit.cost}</strong>
      <h3>Try it in Python</h3>
      <p>{unit.base.prompt}</p>
      {@render examples(unit.base)}
      {#key id}<Trace problem={unit.base} />{/key}
      <button class="primary" onclick={() => go(3, id, 0)}>
        Test my recall →
      </button>
    </section>
    <div class="actions">
      <button
        data-key="previous"
        disabled={position === 0}
        onclick={() => go(2, course[position - 1].id, 0)}
      >
        ← Previous lesson <kbd aria-hidden="true">[</kbd>
      </button><button
        data-key="next"
        disabled={position === course.length - 1}
        onclick={() => go(2, course[position + 1].id, 0)}
      >
        Next lesson → <kbd aria-hidden="true">]</kbd>
      </button>
    </div>
  {:else if page === 5}
    <header>
      <h1>{nav[page]}</h1>
      <div>
        {#if backupTask}<span role="status"><span class="spinner" aria-hidden="true"></span> {backupTask}</span>{/if}
        <button disabled={!!backupTask} onclick={download}>Export</button>
        <button disabled={!!backupTask} onclick={() => document.getElementById("file")?.click()}>
          Restore
        </button><input
          hidden
          id="file"
          type="file"
          accept=".json"
          onchange={(e) => restore(e.currentTarget.files?.[0])}
        />
      </div>
    </header>
    <section>
      <h2>Interview readiness</h2>
      {#if readinessStats.recent.length}<strong>
          {Math.round(
            (100 * readinessStats.passed) / readinessStats.recent.length,
          )}% · {readinessStats.passed} of {readinessStats.recent.length} independent
          solutions
        </strong>
        <p>
          {readinessStats.topics} topics · Last 20 graded first attempts, including
          give-ups.
        </p>
        {#each course as topic}
          {#if readinessStats.recent.some((i) => i.unit === topic.id)}
            <div class="interview-row">
              <Concept id={topic.id} />{topic.title}
              <strong>
                {readinessStats.recent.filter(
                  (i) => i.unit === topic.id && success(i.attempts[0]),
                ).length} / {readinessStats.recent.filter(
                  (i) => i.unit === topic.id,
                ).length}
              </strong>
            </div>
          {/if}
        {/each}
      {:else}<p>Complete a fresh interview to see your score.</p>{/if}
      <button onclick={() => go(6)}>Interview practice</button>
    </section>
    <h2>Review schedule</h2>
    <ReviewCalendar
      reviews={plan.reviews}
      {course}
      {now}
      open={(unit, step) => go(3, unit, step)}
    />
    <section>
      <h2>Independent recall</h2>
      {#each [...new Set(skills)] as skill}
        <p>
          {skill} · {forSkill(skill).filter((e) => e.result === "pass").length} /
          {forSkill(skill).length} attempts
        </p>
        <progress
          max={forSkill(skill).length || 1}
          value={forSkill(skill).filter((e) => e.result === "pass").length}
        ></progress>
      {/each}
      <p>
        {plan.mastered} concepts mastered after a 30-day recall check on every exercise.
      </p>
    </section>
    {#if confusions.length}<h2>Patterns to compare</h2>
      <section>
        {#each confusions as [label, count]}<p>{label} · {count}×</p>{/each}
      </section>{/if}
    {#if weaknesses.length}<h2>AI review themes</h2>
      <section>
        {#each weaknesses as [label, count]}<p>
            {label} · {count}
            {count === 1 ? "assessment" : "assessments"}
          </p>{/each}
      </section>{/if}
    <h2>Journal & submissions</h2>
    <input
      data-search
      placeholder="Search notes, answers or topics…"
      bind:value={search}
    />
    {#each filter as e (e)}<details
        ontoggle={(event) => {
          if (event.currentTarget.open) openSubmission(e, events.indexOf(e));
        }}
      >
        <summary>
          <Concept id={e.unit} />{lessonTitle(e.unit)} · {steps[e.step]} · {e.result}
          · {new Date(e.time).toLocaleString()}
        </summary>
        {#if e.step === 1 && e.traceIndex !== undefined && byId[e.unit]?.checkpoint.cases[e.traceIndex]}
          <p>{byId[e.unit].checkpoint.question}</p>
          <pre>{byId[e.unit].checkpoint.cases[
              e.traceIndex
            ].code.trimEnd()}</pre>
        {/if}
        {#if e.rating}<p>
            {e.rating}{e.suggestion
              ? " · AI suggested " + e.suggestion
              : ""}{e.practiceOnly ? " · Practice only" : ""}
          </p>{/if}
        <pre>{#if e.result !== "note" && [2, 4].includes(e.step)}{#if historyCode[events.indexOf(e)] !== undefined}{historyCode[events.indexOf(e)]}{:else}<span class="spinner" aria-hidden="true"></span>Formatting…{/if}{:else}{e.answer}{/if}</pre>
        {#if e.assessment}<Feedback
            review={e.assessment}
            step={e.step}
            advisory={e.step === 2 || e.step === 4}
          />{/if}
        {#if byId[e.unit] && canGrade(e)}
          {#if historyReview === e}
            <Assess
              unit={e.unit}
              step={e.step}
              {...submittedAnswer(e)}
              assisted={false}
              bind:busy
              previous={e}
              onreview={(updated) => {
                e.assessment = updated.assessment;
                historyReview = undefined;
              }}
            />
          {:else}
            <button disabled={busy} onclick={() => (historyReview = e)}>
              {e.assessment
                ? "Replace old feedback with a grade"
                : "Get feedback"}
            </button>
          {/if}
        {/if}
        {#if byId[e.unit]}<button onclick={() => go(3, e.unit, e.step)}>
            Try again
          </button>{/if}
      </details>{/each}
  {:else if page === 6}
    <InterviewRoom
      {course}
      {events}
      {interviews}
      {frame}
      {persist}
      bind:busy
      {now}
    />
  {:else}
    <header>
      <h1>{mixed ? nav[page] : steps[step]}</h1>
      {#if mixed}<label>
          <input
            type="checkbox"
            disabled={revealed || busy}
            bind:checked={timed}
            onchange={(e) =>
              (deadline = e.currentTarget.checked ? Date.now() + 300000 : 0)}
          />
          5 min timer {deadline ? remaining + "s" : ""}
        </label>
      {:else if step !== 3}<div class="actions">
          {@render knownButton(id)}<button
            disabled={busy}
            onclick={() => go(1)}
          >
            Change topic
          </button>
        </div>{/if}
    </header>
    {#if !mixed}<div class="tabs">
        {#each steps as name, i}<button
            disabled={busy}
            data-key={i === step - 1
              ? "previous"
              : i === step + 1
                ? "next"
                : undefined}
            class={i === step ? "active" : ""}
            onclick={() => go(3, id, i)}
          >
            {name}
          </button>{/each}
      </div>{/if}
    <section>
      <div class="topic-heading">
        <small>
          {step === 3 && !revealed ? "MIXED PATTERNS" : unit.title} · {steps[
            step
          ]}
        </small>
        {#if step !== 3 || revealed}<Concept {id} large />{/if}
      </div>
      {#if step === 0}
        <h2>{unit.explain.title}</h2>
        <p>{unit.explain.example}</p>
        <p>{unit.explain.instructions}</p>
      {:else if step === 1}
        <h2>{unit.checkpoint.question}</h2>
        <pre>{traceCase.code.trimEnd()}</pre>
        {#if Array.isArray(traceCase.answer)}<p>
            Enter a Python list in square brackets.
          </p>{/if}
      {:else}
        <h2>{step === 3 ? unit.recognition : problem.prompt}</h2>
      {/if}
      {#if pendingDraft && !revealed && !choice && answer === starter(step)}<button
          onclick={resumeDraft}
        >
          Resume saved draft
        </button>{/if}
      {#if step === 3}
        <p>
          Choose the closest approach. Explain the clue, why it works and the
          expected complexity.
        </p>
        <div class="actions">
          {#each choices as c, i}<button
              data-key={"choice-" + (i + 1)}
              class={choice === c ? "active" : ""}
              disabled={revealed || busy}
              onclick={() => (choice = c)}
            >
              <kbd aria-hidden="true">{i + 1}</kbd>
              {c}
            </button>{/each}
        </div>
      {:else if step === 2 || step === 4}
        {@render examples(problem)}
        {#if revealed}<pre>{current?.answer ?? answer}</pre>{:else}<div
            inert={busy}
          >
            {#key serial}<Editor bind:value={answer} />{/key}
          </div>{/if}
      {/if}
      {#if step !== 2 && step !== 4}<textarea
          disabled={revealed || busy}
          placeholder="Your answer…"
          bind:value={answer}></textarea>{/if}
      {#if draftError}<p role="alert">
          This browser could not save your draft. Copy it before leaving.
        </p>{/if}
      {#if supported}<p>This attempt counts as supported practice.</p>{/if}
      {#if recall && !revealed}<p class="recall-guide">
          {step === 2 || step === 4
            ? "Test your own code before you reveal the solution."
            : "Recall it aloud, mentally or in writing. Reveal when you’re ready to compare."}
        </p>{/if}
      {#if !done && !revealed}
        <div class="actions">
          {#if recall}<button
              class={{ primary: step !== 2 && step !== 4 }}
              disabled={busy}
              data-key={step === 2 || step === 4 ? undefined : "submit"}
              onclick={() => {
                if (deadline && !remaining) supported = true;
                deadline = 0;
                revealed = true;
                clearDraft();
              }}
            >
              Reveal answer
            </button>{/if}
          {#if !recall || step === 2 || step === 4}
            <button
              class="primary"
              data-key="submit"
              disabled={busy || !answer.trim() || (step === 3 && !choice)}
              onclick={() =>
                step === 0
                  ? (revealed = true)
                  : step === 1
                    ? grade(matchesTrace())
                    : step === 3
                      ? grade(choice === unit.title)
                      : run()}
            >
              {#if busy}<span class="spinner" aria-hidden="true"></span>{/if}{busy
                ? "Working…"
                : step === 2 || step === 4
                  ? "Run tests"
                  : step === 0
                    ? "Check myself"
                    : "Check answer"}
              <kbd aria-hidden="true">{commands.submit}</kbd>
            </button>
          {/if}
          {#if step === 2 || step === 4}<button
              disabled={busy}
              data-key="format"
              onclick={formatDraft}
            >
              Format with Ruff <kbd aria-hidden="true">{commands.format}</kbd>
            </button>{/if}
          {#if step !== 3}<button
              disabled={busy || hint >= hintLimit}
              data-key="hint"
              onclick={() => hint++}
            >
              Hint {hint}/{hintLimit}
              <kbd aria-hidden="true">{commands.hint}</kbd>
            </button>{/if}
        </div>
      {/if}
      {#if !recall && ((!revealed && !draftGrade) || (done && current && !current.assessment))}
        {#key serial}<Assess
            unit={id}
            {step}
            {answer}
            {choice}
            assisted={supported || hint > 0 || (!!deadline && !remaining)}
            bind:busy
            previous={current}
            {traceIndex}
            {verdict}
            onpreview={(grade) => {
              preview = { grade, code: answer, verdict };
              if (verdict !== true) supported = true;
            }}
            onreview={reviewed}
          />{/key}
      {/if}
      {#if !done && draftGrade}
        <Feedback review={draftGrade} {step} advisory />
        <p>
          Draft grade only. Local tests determine your result when you submit.
        </p>
      {/if}
      {#if current?.assessment && !recall}
        <Feedback
          {step}
          review={current.assessment}
          advisory={step === 2 || step === 4}
        />
        {#if step === 0 || step === 3}
          <div class="actions">
            <button onclick={revise} disabled={busy}>Revise answer</button>
            <button onclick={() => (showReference = !showReference)}>
              {showReference ? "Hide" : "Show"} reference explanation
            </button>
          </div>
        {/if}
      {/if}
      {#if step === 1 && hint > 0 && !revealed}<p>{unit.checkpoint.hint}</p>
      {:else if step !== 1 && hint > 0}<p>
          Think about {unit.phase.toLowerCase()}. Target {unit.cost}.
        </p>{/if}
      {#if hint > 1}<p>{unit.lesson}</p>{/if}
      {#if hint === 3}<pre>{problem.code}</pre>{/if}
      {#if recall && !revealed && (step === 2 || step === 4) && report}
        <p>
          {verdict === true
            ? "All tests passed."
            : verdict === false
              ? "Tests failed."
              : "Run tests again to check the current code."}
        </p>
      {:else if !done && !recall && (step === 2 || step === 4)}
        <p role="status">
          {#if verdict !== undefined}
            {verdict ? "All tests passed." : "Tests failed."}
            You can keep editing. Submitting now records {verdict
              ? hint || supported
                ? "a supported pass"
                : "a pass"
              : "a miss"}.
          {:else if report && !tested}
            Code changed. Run tests again before submitting.
          {:else}
            Run tests as often as you like. Only submitting records an attempt.
          {/if}
        </p>
      {/if}
      {#if tested?.error}<pre class="test-fail">{tested.error}</pre>{/if}
      {#if tested?.output}<pre>{tested.output}</pre>{/if}
      {#each tested?.rows ?? [] as row}
        <pre class={row.ok ? "test-pass" : "test-fail"}><strong
            >{row.ok ? "✓ Passed" : "✗ Failed"}</strong
          >  {row.input} → {row.got}{row.ok
            ? ""
            : " · expected " + row.want}</pre>
      {/each}
      {#if !recall && !done && verdict !== undefined}
        <button class="primary" disabled={busy} onclick={submitCode}>
          {step === 4 && !plan.due.length
            ? "Submit & finish"
            : "Submit & continue"} →
        </button>
      {/if}
      {#if revealed}
        <hr />
        {#if recall}
          <h3>Your saved answer</h3>
          {#if editing}
            <textarea
              disabled={busy}
              maxlength="100000"
              aria-label="Card answer"
              bind:value={cardText}></textarea>
            <button disabled={busy || !cardText.trim()} onclick={saveCard}>
              Save card
            </button>
            <button disabled={busy} onclick={() => (editing = false)}>
              Cancel
            </button>
          {:else}
            {#if card}<pre>{card}</pre>{:else}<p>
                No previous written answer.
              </p>{/if}
            <button
              onclick={() => {
                cardText = card || (answer === starter(step) ? "" : answer);
                editing = true;
              }}
            >
              Edit card
            </button>
          {/if}
          <h3>Reference answer</h3>
          {#if step === 2 || step === 4}<pre>{problem.code}</pre>{/if}
        {/if}
        {#if done}<h2>
            {current?.practiceOnly
              ? "Practice recorded"
              : saved === "pass"
                ? "Passed independently"
                : saved === "help"
                  ? current?.assessment &&
                    "fundamental" in current.assessment &&
                    current.assessment.score < 8
                    ? "Partial understanding"
                    : "Completed with support"
                  : "Keep practising"}
          </h2>
          <p>
            {current?.practiceOnly ? "Schedule unchanged" : "Next review"} · {new Date(
              plan.byId[id][step].due,
            ).toLocaleDateString()}
          </p>{/if}
        {#if step === 1}
          <pre>Expected {py(traceCase.answer)}</pre>
          <p>{unit.checkpoint.why}</p>
        {:else if recall || !current?.assessment || showReference || step === 2 || step === 4}
          <h3>{unit.title}</h3>
          <p>{unit.lesson}</p>
          <strong>{unit.cost}</strong>
          {#if step === 3 && choice && choice !== unit.title}<p>
              Compare with {choice} — {course.find((u) => u.title === choice)
                ?.lesson}
            </p>{/if}
        {/if}
        {#if recall && !done}
          {#key serial}<Recall
              unit={id}
              {step}
              {traceIndex}
              {answer}
              {choice}
              {verdict}
              {failed}
              assisted={supported || hint > 0 || !!(deadline && !remaining)}
              incorrect={(step === 1 && !!answer.trim() && !matchesTrace()) ||
                (step === 3 && !!choice && choice !== unit.title)}
              bind:busy
              save={saveReview}
            />{/key}
        {:else if step === 0 && !done}<p>
            Did you describe a use case, how each step preserves your guarantee,
            and the time and space costs?
          </p>
          <button disabled={busy} onclick={() => grade(true)}>
            Yes, all three
          </button><button disabled={busy} onclick={() => grade(false)}>
            Needs review
          </button>{/if}
        {#if done}
          {#if step === 2 || step === 4}<details>
              <summary>
                Reference solution & walkthrough
              </summary>{#key serial}<Trace {problem} />{/key}
            </details>{/if}
          {#if reviewNotes.length}
            {#snippet journalEntry(entry: Attempt)}
              <div class="review-note">
                <strong>
                  {steps[entry.step]} · {new Date(
                    entry.time,
                  ).toLocaleDateString()}
                </strong>
                <p>{entry.answer}</p>
              </div>
            {/snippet}
            <h3>Your notes on {unit.title}</h3>
            {@render journalEntry(reviewNotes[0])}
            {#if reviewNotes.length > 1}
              <details>
                <summary>Earlier notes ({reviewNotes.length - 1})</summary>
                {#each reviewNotes.slice(1) as entry}
                  {@render journalEntry(entry)}
                {/each}
              </details>
            {/if}
          {/if}
          <div class="actions">
            <button
              class="primary"
              data-key="submit"
              disabled={busy}
              onclick={advance}
            >
              {known.includes(id) || current?.practiceOnly
                ? "Finish session"
                : mixed
                  ? "Next challenge"
                  : plan.due.length
                    ? "Next review"
                    : step < 4
                      ? "Continue"
                      : "Finish session"} →
              <kbd aria-hidden="true">{commands.submit}</kbd>
            </button>
            {#if step === 3}{@render knownButton(id)}{/if}
            {#if !current?.assessment || step === 2 || step === 4}<button
                disabled={busy}
                onclick={() => {
                  const old = answer;
                  if (!go(page, id, step, true)) return;
                  hint = 1;
                  if (step === 2 || step === 4) answer = old;
                }}
              >
                Retry with support
              </button>{/if}
            {#if mixed}<button onclick={() => go(3, id, 4)}>
                Try a related coding problem
              </button>{/if}
          </div>
          <textarea
            placeholder="What would you remember next time?"
            data-journal
            disabled={busy}
            bind:value={note}></textarea><button
            data-key="save"
            disabled={!note.trim() || busy}
            onclick={() => log("note", note)}
          >
            Save note <kbd aria-hidden="true">{commands.submit}</kbd>
          </button>
        {/if}
      {/if}
    </section>
  {/if}
</main>
