<script lang="ts">
  import { starter } from "../../lib/answers";
  import { py, steps, type Attempt, isCodingStep } from "../../lib/model";
  import { commands } from "../../layout/shortcuts";
  import Recall from "./Recall.svelte";
  import Trace from "./Trace.svelte";
  import KnownButton from "../../components/KnownButton.svelte";
  import type { StudySession } from "../../session.svelte";
  let { session }: { session: StudySession } = $props();
  const exercise = $derived(session.navigation.exercise);
</script>

{#if exercise.revealed}
  <hr />
  {#if exercise.recall}
    <h3>Your saved answer</h3>
    {#if exercise.editing}
      <textarea
        disabled={session.busy}
        maxlength="100000"
        aria-label="Card answer"
        bind:value={exercise.cardText}></textarea>
      <button
        disabled={session.busy || !exercise.cardText.trim()}
        onclick={session.practice.saveCard}
      >
        Save card
      </button>
      <button
        disabled={session.busy}
        onclick={() => (exercise.editing = false)}
      >
        Cancel
      </button>
    {:else}
      {#if session.practice.card}<pre>{session.practice.card}</pre>{:else}<p>
          No previous written answer.
        </p>{/if}
      <button
        onclick={() => {
          exercise.cardText =
            session.practice.card ||
            (exercise.answer === starter(exercise.step) ? "" : exercise.answer);
          exercise.editing = true;
        }}
      >
        Edit card
      </button>
    {/if}
    <h3>Reference answer</h3>
    {#if isCodingStep(exercise.step)}<pre>{session.practice.problem.code}</pre>{/if}
  {/if}
  {#if exercise.done}<h2>
      {exercise.current?.practiceOnly
        ? "Practice recorded"
        : exercise.current?.result === "pass"
          ? "Passed independently"
          : exercise.current?.result === "help"
            ? exercise.current?.assessment &&
              "fundamental" in exercise.current.assessment &&
              exercise.current.assessment.score < 8
              ? "Partial understanding"
              : "Completed with support"
            : "Keep practising"}
    </h2>
    <p>
      {exercise.current?.practiceOnly ? "Schedule unchanged" : "Next review"} · {new Date(
        session.progress.plan.byId[session.navigation.id][exercise.step].due,
      ).toLocaleDateString()}
    </p>{/if}
  {#if exercise.step === 1}
    <pre>Expected {py(session.practice.traceCase.answer)}</pre>
    <p>{session.practice.unit.checkpoint.why}</p>
  {:else if exercise.recall || !exercise.current?.assessment || exercise.showReference || isCodingStep(exercise.step)}
    <h3>{session.practice.unit.title}</h3>
    <p>{session.practice.unit.lesson}</p>
    <strong>{session.practice.unit.cost}</strong>
    {#if exercise.step === 3 && exercise.choice && exercise.choice !== session.practice.unit.title}<p>
        Compare with {exercise.choice} — {session.progress.course.find(
          (u) => u.title === exercise.choice,
        )?.lesson}
      </p>{/if}
  {/if}
  {#if exercise.recall && !exercise.done}
    {#key exercise}<Recall
        unit={session.navigation.id}
        step={exercise.step}
        traceIndex={exercise.traceIndex}
        answer={exercise.answer}
        choice={exercise.choice}
        verdict={exercise.verdict}
        failed={exercise.failed}
        assisted={exercise.supported ||
          exercise.hint > 0 ||
          !!(session.navigation.deadline && !session.navigation.remaining)}
        incorrect={(exercise.step === 1 &&
          !!exercise.answer.trim() &&
          !session.practice.matchesTrace()) ||
          (exercise.step === 3 &&
            !!exercise.choice &&
            exercise.choice !== session.practice.unit.title)}
        bind:busy={session.busy}
        save={session.practice.saveReview}
      />{/key}
  {:else if exercise.step === 0 && !exercise.done}<p>
      Did you describe a use case, how each step preserves your guarantee, and
      the time and space costs?
    </p>
    <button disabled={session.busy} onclick={() => session.practice.grade(true)}>
      Yes, all three
    </button><button
      disabled={session.busy}
      onclick={() => session.practice.grade(false)}
    >
      Needs review
    </button>{/if}
  {#if exercise.done}
    {#if isCodingStep(exercise.step)}<details>
        <summary>
          Reference solution & walkthrough
        </summary>{#key exercise}<Trace problem={session.practice.problem} />{/key}
      </details>{/if}
    {#if session.practice.reviewNotes.length}
      {#snippet journalEntry(entry: Attempt)}
        <div class="review-note">
          <strong>
            {steps[entry.step]} · {new Date(entry.time).toLocaleDateString()}
          </strong>
          <p>{entry.answer}</p>
        </div>
      {/snippet}
      <h3>Your notes on {session.practice.unit.title}</h3>
      {@render journalEntry(session.practice.reviewNotes[0])}
      {#if session.practice.reviewNotes.length > 1}
        <details>
          <summary>Earlier notes ({session.practice.reviewNotes.length - 1})</summary>
          {#each session.practice.reviewNotes.slice(1) as entry}
            {@render journalEntry(entry)}
          {/each}
        </details>
      {/if}
    {/if}
    <div class="actions">
      <button
        class="primary"
        data-key="submit"
        disabled={session.busy}
        onclick={session.navigation.advance}
      >
        {session.progress.known.includes(session.navigation.id) || exercise.current?.practiceOnly
          ? "Finish session"
          : session.navigation.mixed
            ? "Next challenge"
            : session.progress.plan.due.length
              ? "Next review"
              : exercise.step < 4
                ? "Continue"
                : "Finish session"} →
        <kbd aria-hidden="true">{commands.submit}</kbd>
      </button>
      {#if exercise.step === 3}<KnownButton index={session.navigation.id} {session} />{/if}
      {#if !exercise.current?.assessment || isCodingStep(exercise.step)}<button
          disabled={session.busy}
          onclick={() => {
            const old = exercise.answer;
            if (!session.navigation.go(session.navigation.page, session.navigation.id, exercise.step, true))
              return;
            exercise.hint = 1;
            if (isCodingStep(exercise.step)) exercise.answer = old;
          }}
        >
          Retry with support
        </button>{/if}
      {#if session.navigation.mixed}<button
          onclick={() => session.navigation.go("Practice", session.navigation.id, 4)}
        >
          Try a related coding problem
        </button>{/if}
    </div>
    <textarea
      placeholder="What would you remember next time?"
      data-journal
      disabled={session.busy}
      bind:value={exercise.note}></textarea><button
      data-key="save"
      disabled={!exercise.note.trim() || session.busy}
      onclick={() => session.practice.log("note", exercise.note)}
    >
      Save note <kbd aria-hidden="true">{commands.submit}</kbd>
    </button>
  {/if}
{/if}
