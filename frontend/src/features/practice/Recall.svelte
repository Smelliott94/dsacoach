<script lang="ts">
  import Spinner from "../../components/Spinner.svelte";

  import { request } from "../../lib/api";
  import { ratings, suggested, outcome, type Rating } from "../../lib/study";
  import { isCodingStep, type Attempt, type Assessment } from "../../lib/model";
  import Feedback from "../assessment/Feedback.svelte";
  import { starter } from "../../lib/answers";
  let {
    unit,
    step,
    traceIndex,
    answer,
    choice,
    verdict,
    failed,
    assisted,
    incorrect,
    busy = $bindable(),
    save,
  }: {
    unit: number;
    step: number;
    traceIndex: number;
    answer: string;
    choice: string;
    verdict?: boolean;
    failed: boolean;
    assisted: boolean;
    incorrect: boolean;
    busy: boolean;
    save: (e: Attempt) => Promise<void>;
  } = $props();
  const reviewId = crypto.randomUUID();
  let assessment = $state<Assessment>(),
    message = $state(""),
    previewing = $state(false);
  let suggestion = $derived(assessment ? suggested(assessment) : undefined);
  let coding = $derived(isCodingStep(step));
  let practiceOnly = $derived(
    coding && verdict === undefined && !failed && !assisted,
  );
  async function preview() {
    busy = previewing = true;
    message = "";
    try {
      assessment = coding
        ? await request<Assessment>("assessment/code", "POST", {
            unit,
            step,
            answer,
            test_result:
              verdict === undefined ? null : verdict ? "passed" : "failed",
          })
        : await request<Assessment>("assessment/preview", "POST", {
            unit,
            step,
            traceIndex,
            choice,
            answer,
            time: Date.now(),
            assisted,
          });
    } catch (e) {
      message = String(e) + " You can still rate yourself.";
    } finally {
      busy = previewing = false;
    }
  }
  async function rate(rating: Rating) {
    if (busy) return;
    busy = true;
    try {
      await save({
        unit,
        step,
        time: Date.now(),
        reviewId,
        rating,
        suggestion,
        assessment,
        assisted: assisted || failed,
        practiceOnly,
        tested: verdict,
        traceIndex: step === 1 ? traceIndex : undefined,
        answer:
          step === 3 && choice
            ? choice + " — " + answer
            : answer === starter(step)
              ? ""
              : answer,
        result: outcome(
          rating,
          assisted || failed || practiceOnly,
          incorrect || verdict === false,
        ),
      });
    } catch (e) {
      message = String(e);
    } finally {
      busy = previewing = false;
    }
  }
</script>

<h3>How much did you recall before revealing?</h3>
{#if assessment}
  <Feedback review={assessment} {step} advisory={coding} />
  <p>
    AI suggests <strong>{suggestion}</strong>. Choose any rating to confirm.
  </p>
{:else if answer.trim() && answer !== starter(step)}
  <button disabled={busy} data-key="assess" onclick={preview}>
    {#if previewing}<Spinner />{/if}{previewing
      ? "Assessing…"
      : "Suggest rating with GPT"}
  </button>
  <p>
    Sends the exercise, relevant lesson or test context and your original answer
    to OpenAI using your ChatGPT plan.
  </p>
{/if}
{#if message}<p role="alert">{message}</p>{/if}
{#if practiceOnly}<p>
    Practice only. Run passing code before reveal to advance your schedule. This
    review schedule stays unchanged.
  </p>
{:else if failed || assisted || incorrect}<p>
    This exercise returns tomorrow, regardless of rating.
  </p>
{:else}<p>
    Again adds a retry after another question. Hard returns tomorrow. Good and
    Easy extend due reviews.
  </p>{/if}
<div class="actions">
  {#each ratings as r}<button
      class={{ primary: r === suggestion }}
      disabled={busy}
      onclick={() => rate(r)}
    >
      {r}
    </button>{/each}
</div>
