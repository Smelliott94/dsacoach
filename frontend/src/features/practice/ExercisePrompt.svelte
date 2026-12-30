<script lang="ts">
  import { starter } from "../../lib/answers";
  import { steps, isCodingStep } from "../../lib/model";
  import Concept from "../../components/Concept.svelte";
  import WorkedExamples from "../../components/WorkedExamples.svelte";
  import Editor from "../../components/Editor.svelte";
  import type { StudySession } from "../../session.svelte";
  let { session }: { session: StudySession } = $props();
  const exercise = $derived(session.navigation.exercise);
</script>

<div class="topic-heading">
  <small>
    {exercise.step === 3 && !exercise.revealed
      ? "MIXED PATTERNS"
      : session.practice.unit.title} · {steps[exercise.step]}
  </small>
  {#if exercise.step !== 3 || exercise.revealed}<Concept
      id={session.navigation.id}
      large
    />{/if}
</div>
{#if exercise.step === 0}
  <h2>{session.practice.unit.explain.title}</h2>
  <p>{session.practice.unit.explain.example}</p>
  <p>{session.practice.unit.explain.instructions}</p>
{:else if exercise.step === 1}
  <h2>{session.practice.unit.checkpoint.question}</h2>
  <pre>{session.practice.traceCase.code.trimEnd()}</pre>
  {#if Array.isArray(session.practice.traceCase.answer)}<p>
      Enter a Python list in square brackets.
    </p>{/if}
{:else}
  <h2>
    {exercise.step === 3 ? session.practice.unit.recognition : session.practice.problem.prompt}
  </h2>
{/if}
{#if exercise.pendingDraft && !exercise.revealed && !exercise.choice && exercise.answer === starter(exercise.step)}<button
    onclick={session.practice.resumeDraft}
  >
    Resume saved draft
  </button>{/if}
{#if exercise.step === 3}
  <p>
    Choose the closest approach. Explain the clue, why it works and the expected
    complexity.
  </p>
  <div class="actions">
    {#each exercise.choices as c, i}<button
        data-key={"choice-" + (i + 1)}
        class={exercise.choice === c ? "active" : ""}
        disabled={exercise.revealed || session.busy}
        onclick={() => (exercise.choice = c)}
      >
        <kbd aria-hidden="true">{i + 1}</kbd>
        {c}
      </button>{/each}
  </div>
{:else if isCodingStep(exercise.step)}
  <WorkedExamples task={session.practice.problem} />
  {#if exercise.revealed}<pre>{exercise.current?.answer ??
        exercise.answer}</pre>{:else}<div inert={session.busy}>
      {#key exercise}<Editor bind:value={exercise.answer} />{/key}
    </div>{/if}
{/if}
{#if !isCodingStep(exercise.step)}<textarea
    disabled={exercise.revealed || session.busy}
    placeholder="Your answer…"
    bind:value={exercise.answer}></textarea>{/if}
{#if exercise.draftError}<p role="alert">
    This browser could not save your draft. Copy it before leaving.
  </p>{/if}
{#if exercise.supported}<p>This attempt counts as supported practice.</p>{/if}
{#if exercise.recall && !exercise.revealed}<p class="recall-guide">
    {isCodingStep(exercise.step)
      ? "Test your own code before you reveal the solution."
      : "Recall it aloud, mentally or in writing. Reveal when you’re ready to compare."}
  </p>{/if}
