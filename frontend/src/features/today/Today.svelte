<script lang="ts">
  import {
    Check,
    RefreshCw,
    Star,
    ChevronRight,
    ArrowRight,
  } from "@lucide/svelte";
  import { steps } from "../../lib/model";
  import KnownButton from "../../components/KnownButton.svelte";
  import type { StudySession } from "../../session.svelte";
  let { session }: { session: StudySession } = $props();
  const trail = new URL("../../assets/trail.svg", import.meta.url).href;
  let today = $derived(
    session.progress.events.filter(
      (e) =>
        e.result !== "note" &&
        new Date(e.time).toDateString() ===
          new Date(session.now).toDateString(),
    ),
  );
</script>

<header>
  <h1>{session.navigation.page}</h1>
  <span>
    {new Date(session.now).toLocaleDateString(undefined, {
      weekday: "long",
      day: "numeric",
      month: "long",
    })}
  </span>
</header>
<section class="hero">
  <img src={trail} alt="" />
  {#if session.progress.target}
    <small>
      {session.progress.plan.due.length ? "DUE FOR REVIEW" : "YOUR NEXT SESSION"}
    </small>
    <h2>
      {session.progress.target.step === 3
        ? "Mystery pattern"
        : session.progress.byId[session.progress.target.unit].title}
    </h2>
    <p>
      {session.progress.target.step === 3
        ? "Mixed practice"
        : session.progress.byId[session.progress.target.unit].phase} · {steps[
        session.progress.target.step
      ]} · 20–30 min
    </p>
    <button class="primary" data-key="resume" onclick={session.navigation.resume}>
      {session.progress.events.length ? "Continue session" : "Start session"}
      <ArrowRight size={16} aria-hidden="true" />
      <kbd aria-hidden="true">Enter</kbd>
    </button>
    {#if session.progress.target.step !== 3}<KnownButton
        index={session.progress.target.unit}
        {session}
      />{/if}
  {:else}
    <h2>All concepts marked as known</h2>
    <p>Open a lesson in Roadmap to resume reviews.</p>
    <button class="primary" onclick={() => session.navigation.go("Roadmap")}>
      View roadmap →
    </button>
  {/if}
</section>
{#if session.progress.readinessStats.due.length}<section>
    <h2>Interview follow-up</h2>
    <p>{session.progress.readinessStats.due.length} topics ready for a fresh problem.</p>
    <button onclick={() => session.navigation.go("Interview")}>
      Open interview practice
    </button>
  </section>{/if}
<div class="metrics">
  {#each [{ Icon: Check, count: today.length, label: "Attempts today" }, { Icon: RefreshCw, count: session.progress.plan.due.length, label: "Reviews due" }, { Icon: Star, count: session.progress.plan.mastered, label: "Concepts mastered" }] as { Icon, count, label }, i}
    <button
      onclick={() =>
        i === 1 && session.progress.plan.due.length && session.progress.target
          ? session.navigation.go("Practice", session.progress.target.unit, session.progress.target.step)
          : session.navigation.go("Progress")}
    >
      <span class={"badge c" + i}>
        <Icon size={24} aria-hidden="true" />
      </span>
      <div><strong>{count}</strong>{label}</div>
    </button>
  {/each}
</div>
{#if session.progress.target}
  <header>
    <h2>Session plan</h2>
    <button class="link" onclick={() => session.navigation.go("Roadmap")}>
      View roadmap →
    </button>
  </header>
  <section class="rows">
    {#each steps as name, i}
      <button
        onclick={() =>
          session.progress.target &&
          session.navigation.go(i === 0 ? "Lessons" : "Practice", session.progress.target.unit, i)}
      >
        <b
          class={session.progress.plan.byId[session.progress.target.unit][i].passed
            ? "check"
            : ""}
        >
          {#if session.progress.plan.byId[session.progress.target.unit][i].passed}<Check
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
