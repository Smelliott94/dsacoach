<script lang="ts">
  import PythonFrame from "../../components/PythonFrame.svelte";
  import Spinner from "../../components/Spinner.svelte";

  import { request } from "../../lib/api";
  import { runPython, testVerdict } from "../../lib/runtime";
  import {
    readiness,
    success,
    type Submission,
    type Interview,
    type Grade,
  } from "../../lib/study";
  import type { Attempt, Unit } from "../../lib/model";
  import { py } from "../../lib/model";
  import { starter } from "../../lib/answers";
  import Editor from "../../components/Editor.svelte";
  import Concept from "../../components/Concept.svelte";
  let {
    course,
    events,
    interviews,
    persist,
    busy = $bindable(),
    now,
  }: {
    course: Unit[];
    events: Attempt[];
    interviews: Interview[];
    persist: (i: Interview) => Promise<void>;
    busy: boolean;
    now: number;
  } = $props();
  let frame = $state<HTMLIFrameElement>()!;
  let selected = $state(""),
    code = $state(""),
    explanation = $state(""),
    message = $state(""),
    working = $state(""),
    editing = $state(false);
  let stats = $derived(readiness(interviews, now));
  let active = $derived(interviews.find((i) => i.id === selected));
  const item = $derived(active!);
  const topic = $derived(course.find((u) => u.id === active?.unit));
  let last = $derived(active?.attempts.at(-1));
  let available = $derived(interviews.filter((i) => !i.disputed));
  let studied = $derived(
    course.filter((u) =>
      events.some((e) => e.unit === u.id && e.result !== "note"),
    ),
  );
  const g = $derived(last?.grade!);
  function open(i: Interview, retry = false) {
    selected = i.id;
    editing = retry || !i.attempts.length;
    message = "";
    code = starter(2);
    explanation = "";
    if (editing)
      try {
        const raw = localStorage.getItem(draftKey(i));
        if (raw) {
          const draft = JSON.parse(raw);
          code = draft.code;
          explanation = draft.explanation;
        }
      } catch {
        message = "Could not restore your local draft.";
      }
  }
  function draftKey(i: Interview) {
    return "dsacoach.interview." + i.id + "." + i.attempts.length;
  }
  $effect(() => {
    if (!editing || !active || busy) return;
    try {
      localStorage.setItem(
        draftKey(active),
        JSON.stringify({ code, explanation }),
      );
    } catch {
      message = "Unable to save this draft. Copy it before leaving.";
    }
  });
  async function task(label: string, action: () => Promise<void>) {
    if (busy) return;
    busy = true;
    working = label;
    message = "";
    try {
      await action();
    } catch (e) {
      message = String(e);
    } finally {
      busy = false;
      working = "";
    }
  }
  function cases(i: Interview): [unknown, unknown][] {
    return i.puzzle.tests.map((t) => [
      JSON.parse(t.argument),
      JSON.parse(t.expected),
    ]);
  }
  async function check(i: Interview, source: string) {
    const result = await runPython(frame, source, cases(i));
    const verdict = testVerdict(result);
    if (verdict === undefined)
      throw Error(result.error || "Runner unavailable. Try again.");
    return verdict && result.rows?.length === i.puzzle.tests.length;
  }
  const follow = $derived(
    stats.due.find(
      (i) =>
        course.some((u) => u.id === i.unit) &&
        !available.some((j) => j.unit === i.unit && !j.attempts.length),
    ),
  );
  async function generate() {
    const pool = studied.length ? studied : course;
    const fresh = pool.filter(
      (u) => !stats.recent.some((i) => i.unit === u.id),
    );
    const options = fresh.length ? fresh : pool;
    const unit =
      follow?.unit ?? options[Math.floor(Math.random() * options.length)].id;
    const avoid = interviews
      .filter((i) => i.unit === unit)
      .slice(-10)
      .map((i) => i.puzzle.prompt);
    const i = await request<Interview>("interview", "POST", {
      unit,
      avoid,
      focus: follow?.attempts[0].grade?.feedback ?? "",
    });
    working = "Checking examples and edge cases…";
    const topic = course.find((u) => u.id === unit)!.title.toLowerCase();
    if (
      interviews.some(
        (saved) =>
          saved.puzzle.prompt.trim().toLowerCase() ===
          i.puzzle.prompt.trim().toLowerCase(),
      ) ||
      (i.puzzle.prompt + " " + i.puzzle.constraints)
        .toLowerCase()
        .includes(topic) ||
      i.puzzle.reference.trim() === i.puzzle.simple.trim() ||
      !(await check(i, i.puzzle.reference)) ||
      !(await check(i, i.puzzle.simple))
    )
      throw Error(
        "The generated problem failed validation. Try a fresh problem. Your score is unchanged.",
      );
    await persist(i);
    open(i);
  }
  async function grade(i: Interview) {
    working = "Reviewing your explanation…";
    const grade = await request<Grade>("interview/grade", "POST", i);
    const attempts = [...i.attempts];
    attempts[attempts.length - 1] = { ...attempts.at(-1)!, grade };
    await persist({ ...i, attempts });
  }
  async function finish(i: Interview, gaveUp = false) {
    const passed = gaveUp ? false : await check(i, code);
    const attempt: Submission = {
      code: code.slice(0, 20000),
      explanation,
      time: Date.now(),
      passed,
      gaveUp,
    };
    const saved = { ...i, attempts: [...i.attempts, attempt] };
    await persist(saved);
    editing = false;
    try {
      localStorage.removeItem(draftKey(i));
    } catch {
      message = "Could not clear the local draft.";
    }
    if (!gaveUp) await grade(saved);
  }
  async function dispute(i: Interview) {
    await persist({ ...i, disputed: true });
    selected = "";
    message = "Problem excluded from readiness and follow-up practice.";
  }
</script>

{#if !active || editing}
  <PythonFrame bind:frame />
{/if}

<header>
  <h1>Interview practice</h1>
  {#if active}<button
      disabled={busy}
      onclick={() => {
        selected = "";
        message = "";
      }}
    >
      All problems
    </button>{/if}
</header>
{#if message}<p role="alert">{message}</p>{/if}
{#if working}<p role="status">
    <Spinner />{working}
  </p>{/if}
{#if !active}
  <section>
    <small>Interview readiness</small>
    <h2>
      {stats.recent.length
        ? Math.round((100 * stats.passed) / stats.recent.length) +
          "% · " +
          stats.passed +
          " of " +
          stats.recent.length +
          " solved independently"
        : "Try an unfamiliar problem"}
    </h2>
    <p>
      Only your first submitted solution counts. Explain the approach, costs and
      edge cases. Retries are for practice.
    </p>
    {#if follow}<p>A fresh problem for a missed topic is due.</p>
    {:else if stats.due.length}<p>
        Open the saved follow-up below to practice a missed topic.
      </p>{/if}
    <button
      class="primary"
      disabled={busy}
      onclick={() => task("Creating a new problem…", generate)}
    >
      Generate {follow ? "follow-up" : "problem"} with GPT
    </button>
    <p>
      Sends the selected topic, recent prompts for it and any relevant feedback
      to OpenAI using your ChatGPT plan.
    </p>
  </section>
  {#if available.length}<h2>Saved problems</h2>
    <section class="rows">
      {#each [...available].reverse() as i}
        <button disabled={busy} onclick={() => open(i)}>
          <div>
            {i.puzzle.prompt.length > 105
              ? i.puzzle.prompt.slice(0, 105) + "…"
              : i.puzzle.prompt}
            <p>
              {!i.attempts.length
                ? stats.due.some((d) => d.unit === i.unit)
                  ? "Follow-up ready"
                  : "Ready to solve"
                : !i.attempts.at(-1)?.grade && !i.attempts.at(-1)?.gaveUp
                  ? "Grading pending"
                  : success(i.attempts[0])
                    ? "Solved independently"
                    : "Review and retry"}
            </p>
          </div>
        </button>
      {/each}
    </section>{/if}
{:else}
  <section>
    <small>
      {item.attempts.length && editing
        ? "Practice retry"
        : "Interview question"}
    </small>
    <h2>{item.puzzle.prompt}</h2>
    <p>{item.puzzle.constraints}</p>
    {#each item.puzzle.tests.slice(0, 2) as t}<pre>solve({py(
          JSON.parse(t.argument),
        )}) → {py(JSON.parse(t.expected))}</pre>{/each}
    {#if editing}
      <div inert={busy}><Editor bind:value={code} /></div>
      <h3><label for="explanation">Explain your solution</label></h3>
      <textarea
        id="explanation"
        disabled={busy}
        maxlength="8000"
        bind:value={explanation}
        placeholder="Why does it work? Include time, space and edge cases. Type or use dictation."
      ></textarea>
      {#if code.length > 20000}<p role="alert">
          Shorten your code to 20,000 characters to submit.
        </p>{/if}
      <p>
        Your draft stays in this browser. Submitting runs all tests locally and
        sends the problem, code and explanation to OpenAI for assessment using
        your ChatGPT plan.
      </p>
      <div class="actions">
        <button
          disabled={busy ||
            !explanation.trim() ||
            !code.trim() ||
            code === starter(2) ||
            code.length > 20000}
          class="primary"
          onclick={() => task("Running tests…", () => finish(item))}
        >
          Submit interview
        </button>
        <button
          disabled={busy}
          onclick={() => {
            if (confirm("Reveal the solution and record a give-up?"))
              task("Saving…", () => finish(item, true));
          }}
        >
          Give up & reveal
        </button>
      </div>
    {:else if last}
      {#if topic}<div class="topic-heading">
          <strong>{topic.title}</strong><Concept id={topic.id} large />
        </div>{/if}
      {#if item.attempts.length > 1}<small>
          Practice retry · original score unchanged
        </small>{/if}
      <h2>
        {last.gaveUp
          ? "Solution revealed"
          : !last.grade
            ? "Grading pending"
            : success(last)
              ? "All five criteria met"
              : "Needs practice"}
      </h2>
      <p>
        {last.passed
          ? "✓ Passed tests"
          : last.gaveUp
            ? "Gave up"
            : "✗ Failed tests"}
      </p>
      {#if last.grade}
        {#each [[g.efficiency, "Efficiency"], [g.reasoning, "Reasoning"], [g.complexity, "Time and space analysis"], [g.edgeCases, "Edge cases"]] as row}
          <div>{row[0] ? "✓" : "✗"} {row[1]}</div>
        {/each}
        <p>{g.feedback}</p>
      {:else if !last.gaveUp}
        <button
          disabled={busy}
          onclick={() => task("Retrying…", () => grade(item))}
        >
          Retry GPT grading
        </button>
      {/if}
      <details>
        <summary>Your submission</summary>
        <pre>{last.code}</pre>
        <p>{last.explanation}</p>
      </details>
      <details>
        <summary>Reference solution</summary>
        <pre>{item.puzzle.reference}</pre>
      </details>
      {#if !success(last) && (last.grade || last.gaveUp) && item.attempts.length === 1}<p>
          A fresh problem on this topic will be due tomorrow. Practice retries
          leave your first result unchanged.
        </p>{/if}
      {#if last.grade || last.gaveUp}<button
          disabled={busy}
          onclick={() => open(item, true)}
        >
          Retry for practice
        </button>{/if}
    {/if}
    <hr />
    <button
      disabled={busy}
      onclick={() => {
        if (confirm("Exclude this problem and its results from readiness?"))
          task("Saving…", () => dispute(item));
      }}
    >
      Flag faulty problem
    </button>
  </section>
{/if}
