<script lang="ts">
  import { steps } from "../../lib/model";
  import KnownButton from "../../components/KnownButton.svelte";
  import ExercisePrompt from "./ExercisePrompt.svelte";
  import ExerciseControls from "./ExerciseControls.svelte";
  import TestResults from "./TestResults.svelte";
  import ExerciseReview from "./ExerciseReview.svelte";
  import type { StudySession } from "../../session.svelte";
  let { session }: { session: StudySession } = $props();
  const exercise = $derived(session.navigation.exercise);
</script>

<header>
  <h1>{session.navigation.mixed ? session.navigation.page : steps[exercise.step]}</h1>
  {#if session.navigation.mixed}<label>
      <input
        type="checkbox"
        disabled={exercise.revealed || session.busy}
        bind:checked={session.navigation.timed}
        onchange={(e) =>
          (session.navigation.deadline = e.currentTarget.checked
            ? Date.now() + 300000
            : 0)}
      />
      5 min timer {session.navigation.deadline ? session.navigation.remaining + "s" : ""}
    </label>
  {:else if exercise.step !== 3}<div class="actions">
      <KnownButton index={session.navigation.id} {session} /><button
        disabled={session.busy}
        onclick={() => session.navigation.go("Roadmap")}
      >
        Change topic
      </button>
    </div>{/if}
</header>
{#if !session.navigation.mixed}<div class="tabs">
    {#each steps as name, i}<button
        disabled={session.busy}
        data-key={i === exercise.step - 1
          ? "previous"
          : i === exercise.step + 1
            ? "next"
            : undefined}
        class={i === exercise.step ? "active" : ""}
        onclick={() => session.navigation.go("Practice", session.navigation.id, i)}
      >
        {name}
      </button>{/each}
  </div>{/if}
<section>
  <ExercisePrompt {session} /><ExerciseControls {session} /><TestResults
    {session}
  /><ExerciseReview {session} />
</section>
