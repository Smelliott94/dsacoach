<script lang="ts">
  import { isCodingStep } from "../../lib/model";
  import { commands } from "../../layout/shortcuts";
  import Spinner from "../../components/Spinner.svelte";
  import Assess from "../assessment/Assess.svelte";
  import Feedback from "../assessment/Feedback.svelte";
  import type { StudySession } from "../../session.svelte";
  let { session }: { session: StudySession } = $props();
  const exercise = $derived(session.exercise);
</script>

{#if !exercise.done && !exercise.revealed}
  <div class="actions">
    {#if exercise.recall}<button
        class={{ primary: !isCodingStep(exercise.step) }}
        disabled={session.busy}
        data-key={isCodingStep(exercise.step) ? undefined : "submit"}
        onclick={() => {
          if (session.deadline && !session.remaining) exercise.supported = true;
          session.deadline = 0;
          exercise.revealed = true;
          session.clearDraft();
        }}
      >
        Reveal answer
      </button>{/if}
    {#if !exercise.recall || isCodingStep(exercise.step)}
      <button
        class="primary"
        data-key="submit"
        disabled={session.busy ||
          !exercise.answer.trim() ||
          (exercise.step === 3 && !exercise.choice)}
        onclick={() =>
          exercise.step === 0
            ? (exercise.revealed = true)
            : exercise.step === 1
              ? session.grade(session.matchesTrace())
              : exercise.step === 3
                ? session.grade(exercise.choice === session.unit.title)
                : session.run()}
      >
        {#if session.busy}<Spinner />{/if}{session.busy
          ? "Working…"
          : isCodingStep(exercise.step)
            ? "Run tests"
            : exercise.step === 0
              ? "Check myself"
              : "Check answer"}
        <kbd aria-hidden="true">{commands.submit}</kbd>
      </button>
    {/if}
    {#if isCodingStep(exercise.step)}<button
        disabled={session.busy}
        data-key="format"
        onclick={session.formatDraft}
      >
        Format with Ruff <kbd aria-hidden="true">{commands.format}</kbd>
      </button>{/if}
    {#if exercise.step !== 3}<button
        disabled={session.busy || exercise.hint >= exercise.hintLimit}
        data-key="hint"
        onclick={() => exercise.hint++}
      >
        Hint {exercise.hint}/{exercise.hintLimit}
        <kbd aria-hidden="true">{commands.hint}</kbd>
      </button>{/if}
  </div>
{/if}
{#if !exercise.recall && ((!exercise.revealed && !exercise.draftGrade) || (exercise.done && exercise.current && !exercise.current.assessment))}
  {#key exercise}<Assess
      unit={session.id}
      step={exercise.step}
      answer={exercise.answer}
      choice={exercise.choice}
      assisted={exercise.supported ||
        exercise.hint > 0 ||
        (!!session.deadline && !session.remaining)}
      bind:busy={session.busy}
      previous={exercise.current}
      traceIndex={exercise.traceIndex}
      verdict={exercise.verdict}
      onpreview={(grade) => {
        exercise.preview = {
          grade,
          code: exercise.answer,
          verdict: exercise.verdict,
        };
        if (exercise.verdict !== true) exercise.supported = true;
      }}
      onreview={session.reviewed}
    />{/key}
{/if}
{#if !exercise.done && exercise.draftGrade}
  <Feedback review={exercise.draftGrade} step={exercise.step} advisory />
  <p>Draft grade only. Local tests determine your result when you submit.</p>
{/if}
{#if exercise.current?.assessment && !exercise.recall}
  <Feedback
    step={exercise.step}
    review={exercise.current.assessment}
    advisory={isCodingStep(exercise.step)}
  />
  {#if exercise.step === 0 || exercise.step === 3}
    <div class="actions">
      <button onclick={session.revise} disabled={session.busy}>
        Revise answer
      </button>
      <button
        onclick={() => (exercise.showReference = !exercise.showReference)}
      >
        {exercise.showReference ? "Hide" : "Show"} reference explanation
      </button>
    </div>
  {/if}
{/if}
{#if exercise.step === 1 && exercise.hint > 0 && !exercise.revealed}<p>
    {session.unit.checkpoint.hint}
  </p>
{:else if exercise.step !== 1 && exercise.hint > 0}<p>
    Think about {session.unit.phase.toLowerCase()}. Target {session.unit.cost}.
  </p>{/if}
{#if exercise.hint > 1}<p>{session.unit.lesson}</p>{/if}
{#if exercise.hint === 3}<pre>{session.problem.code}</pre>{/if}
