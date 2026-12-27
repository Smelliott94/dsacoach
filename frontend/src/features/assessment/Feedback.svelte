<script lang="ts">
  import type { Assessment } from "../../lib/model";
  let {
    review,
    step,
    advisory = false,
  }: { review: Assessment; step?: number; advisory?: boolean } = $props();
</script>

<div class="feedback">
  <small>{review.model} · {advisory ? "Code feedback" : "Assessment"}</small>
  {#if "walkthrough" in review}
    {#if review.score !== undefined}<h2>
        {review.score}/10 · Trace accuracy
      </h2>{/if}
    <strong>Step by step</strong>
    <p>{review.walkthrough}</p>
  {:else if "behavior" in review}
    {#if "requirements" in review}
      <h2>{review.score}/10 · Implementation</h2>
      <div class="scores">
        <span>Correctness {review.correctness}/6</span>
        <span>Requirements {review.requirements}/2</span>
        <span>Efficiency {review.efficiency_points}/2</span>
      </div>
    {/if}
    <strong>How your code works</strong>
    <p>{review.behavior}</p>
    <strong>Time and space</strong>
    <p>{review.efficiency}</p>
    {#if "improved_code" in review}
      <h3>Refining your approach</h3>
      <p>{review.improvement}</p>
      <pre><code>{review.improved_code.trimEnd()}</code></pre>
      <h3>Interview recommendation</h3>
      <p>{review.interview_reason}</p>
      {#if review.interview_code.trim() === review.improved_code.trim()}
        <p>The implementation above is also the interview recommendation.</p>
      {:else}
        <pre><code>{review.interview_code.trimEnd()}</code></pre>
      {/if}
      <small>AI examples · Syntax checked, not run against the tests</small>
    {:else if review.improvement.trim()}
      <strong>Suggested change</strong>
      <p>{review.improvement}</p>
    {/if}
  {:else if advisory}
    <p>Saved feedback from the earlier grading rubric</p>
    <p>{review.strength}</p>
    <p>{review.improvement}</p>
  {:else}
    <h2>
      {review.score}/10 · {review.fundamental
        ? "Core misconception"
        : review.score >= 9
          ? "Strong understanding"
          : review.score === 8
            ? "Good understanding"
            : review.score >= 5
              ? "Partially correct"
              : "Needs review"}
    </h2>
    <div class="scores">
      <span>
        {step === 3 ? "Approach" : "Mechanism"}
        {review.correctness}/4
      </span>
      <span>
        {step === 3 ? "Justification" : "Invariant"}
        {review.reasoning}/3
      </span>
      <span>Complexity {review.complexity}/2</span>
      <span>{step === 3 ? "Clue" : "Use case"} {review.limitations}/1</span>
    </div>
    <strong>What you understood</strong>
    <p>{review.strength}</p>
    <strong>What to improve</strong>
    <p>{review.improvement}</p>
    <strong>Try explaining this</strong>
    <p>{review.follow_up}</p>
  {/if}
</div>

<style>
  .feedback {
    padding: 20px;
    border-radius: 14px;
    background: #f0f6f2;
    margin: 18px 0;
    overflow-wrap: anywhere;
  }
  small + strong {
    display: block;
    margin-top: 14px;
  }
  .scores {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin: 14px 0 20px;
  }
  span {
    padding: 5px 10px;
    border-radius: 8px;
    background: white;
    font-size: 13px;
  }
  p {
    margin: 4px 0 14px;
  }
  p:last-child {
    margin: 0;
  }
</style>
