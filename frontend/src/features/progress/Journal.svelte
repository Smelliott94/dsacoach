<script lang="ts">
  import { submittedAnswer } from "../../lib/answers";
  import { steps, type Attempt, isCodingStep } from "../../lib/model";
  import Concept from "../../components/Concept.svelte";
  import Spinner from "../../components/Spinner.svelte";
  import Feedback from "../assessment/Feedback.svelte";
  import Assess from "../assessment/Assess.svelte";
  import type { StudySession } from "../../session.svelte";
  let { session }: { session: StudySession } = $props();
  let historyReview = $state<Attempt>();
  let filter = $derived(
    session.progress.events
      .filter((e) =>
        (session.progress.lessonTitle(e.unit) + e.answer + e.result)
          .toLowerCase()
          .includes(session.navigation.search.toLowerCase()),
      )
      .reverse(),
  );
  function canGrade(event: Attempt) {
    if (event.result === "note" || !event.answer.trim() || event.practiceOnly)
      return false;
    if (event.step === 1 && event.traceIndex === undefined) return false;
    if (!event.assessment) return true;
    if (isCodingStep(event.step)) return !("improved_code" in event.assessment);
    return event.step === 1 && !("score" in event.assessment);
  }
</script>

<h2>Journal & submissions</h2>
<input
  data-search
  placeholder="Search notes, answers or topics…"
  bind:value={session.navigation.search}
/>
{#each filter as e (e)}<details
    ontoggle={(event) => {
      if (event.currentTarget.open)
        session.runner.openSubmission(e, session.progress.events.indexOf(e));
    }}
  >
    <summary>
      <Concept id={e.unit} />{session.progress.lessonTitle(e.unit)} · {steps[e.step]} · {e.result}
      · {new Date(e.time).toLocaleString()}
    </summary>
    {#if e.step === 1 && e.traceIndex !== undefined && session.progress.byId[e.unit]?.checkpoint.cases[e.traceIndex]}
      <p>{session.progress.byId[e.unit].checkpoint.question}</p>
      <pre>{session.progress.byId[e.unit].checkpoint.cases[
          e.traceIndex
        ].code.trimEnd()}</pre>
    {/if}
    {#if e.rating}<p>
        {e.rating}{e.suggestion
          ? " · AI suggested " + e.suggestion
          : ""}{e.practiceOnly ? " · Practice only" : ""}
      </p>{/if}
    <pre>{#if e.result !== "note" && isCodingStep(e.step)}{#if session.runner.historyCode[session.progress.events.indexOf(e)] !== undefined}{session
            .runner.historyCode[session.progress.events.indexOf(e)]}{:else}<Spinner
          />Formatting…{/if}{:else}{e.answer}{/if}</pre>
    {#if e.assessment}<Feedback
        review={e.assessment}
        step={e.step}
        advisory={isCodingStep(e.step)}
      />{/if}
    {#if session.progress.byId[e.unit] && canGrade(e)}
      {#if historyReview === e}
        <Assess
          unit={e.unit}
          step={e.step}
          {...submittedAnswer(e)}
          assisted={false}
          bind:busy={session.busy}
          previous={e}
          onreview={(updated) => {
            e.assessment = updated.assessment;
            historyReview = undefined;
          }}
        />
      {:else}
        <button disabled={session.busy} onclick={() => (historyReview = e)}>
          {e.assessment ? "Replace old feedback with a grade" : "Get feedback"}
        </button>
      {/if}
    {/if}
    {#if session.progress.byId[e.unit]}<button
        onclick={() => session.navigation.go("Practice", e.unit, e.step)}
      >
        Try again
      </button>{/if}
  </details>{/each}
