<script lang="ts">
  import { isCodingStep } from "../../lib/model";
  import type { StudySession } from "../../session.svelte";
  let { session }: { session: StudySession } = $props();
  const exercise = $derived(session.navigation.exercise);
</script>

{#if exercise.recall && !exercise.revealed && isCodingStep(exercise.step) && exercise.report}
  <p>
    {exercise.verdict === true
      ? "All tests passed."
      : exercise.verdict === false
        ? "Tests failed."
        : "Run tests again to check the current code."}
  </p>
{:else if !exercise.done && !exercise.recall && isCodingStep(exercise.step)}
  <p role="status">
    {#if exercise.verdict !== undefined}
      {exercise.verdict ? "All tests passed." : "Tests failed."}
      You can keep editing. Submitting now records {exercise.verdict
        ? exercise.hint || exercise.supported
          ? "a supported pass"
          : "a pass"
        : "a miss"}.
    {:else if exercise.report && !exercise.tested}
      Code changed. Run tests again before submitting.
    {:else}
      Run tests as often as you like. Only submitting records an attempt.
    {/if}
  </p>
{/if}
{#if exercise.tested?.error}<pre class="test-fail">{exercise.tested
      .error}</pre>{/if}
{#if exercise.tested?.output}<pre>{exercise.tested.output}</pre>{/if}
{#each exercise.tested?.rows ?? [] as row}
  <pre class={row.ok ? "test-pass" : "test-fail"}><strong
      >{row.ok ? "✓ Passed" : "✗ Failed"}</strong
    >  {row.input} → {row.got}{row.ok ? "" : " · expected " + row.want}</pre>
{/each}
{#if !exercise.recall && !exercise.done && exercise.verdict !== undefined}
  <button class="primary" disabled={session.busy} onclick={session.practice.submitCode}>
    {exercise.step === 4 && !session.progress.plan.due.length
      ? "Submit & finish"
      : "Submit & continue"} →
  </button>
{/if}
