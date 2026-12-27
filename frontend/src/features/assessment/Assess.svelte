<script lang="ts">
  import Spinner from "../../components/Spinner.svelte";

  import { commands } from "../../layout/shortcuts";
  import { isCodingStep, type Attempt, type CodeGrade } from "../../lib/model";
  let {
    unit,
    step,
    answer,
    choice,
    assisted,
    busy = $bindable(false),
    previous,
    traceIndex,
    verdict,
    onpreview,
    onreview,
  }: {
    unit: number;
    step: number;
    answer: string;
    choice: string;
    assisted: boolean;
    busy: boolean;
    previous?: Attempt;
    traceIndex?: number;
    verdict?: boolean;
    onpreview?: (grade: CodeGrade) => void;
    onreview: (event: Attempt) => void;
  } = $props();
  let coding = $derived(isCodingStep(step));
  let preview = $derived(coding && !previous);
  const model = "auto";
  let message = $state(""),
    waiting = $state(false);
  let requestTime = 0,
    prior = "";
  async function assess() {
    if (busy) return;
    const key = JSON.stringify([answer, choice, model, traceIndex]);
    if (key !== prior) {
      requestTime = Date.now();
      prior = key;
    }
    busy = waiting = true;
    message = "";
    try {
      const payload = preview
        ? {
            unit,
            step,
            answer,
            model,
            test_result:
              verdict === undefined ? null : verdict ? "passed" : "failed",
          }
        : {
            unit,
            step,
            answer,
            model,
            traceIndex: step === 1 ? traceIndex : undefined,
            choice: step === 3 ? choice : "",
            assisted,
            feedback_only: !!previous,
            time: previous?.time ?? requestTime,
          };
      const response = await fetch(
        preview ? "/api/assessment/code" : "/api/assessment",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        },
      );
      const data = await response.json();
      if (response.ok && preview) onpreview?.(data);
      else if (response.ok) onreview(data);
      else
        message =
          typeof data.detail === "string"
            ? data.detail
            : "Review unavailable. Check your answer and retry.";
    } catch {
      message = "Could not reach the local coach. Your answer is still here.";
    } finally {
      busy = waiting = false;
    }
  }
</script>

<div class="assess">
  <div class="actions">
    <button
      class="primary"
      disabled={busy ||
        !answer.trim() ||
        answer.length > 20000 ||
        (step === 3 && !choice)}
      data-key="assess"
      onclick={assess}
    >
      {#if waiting}<Spinner />{/if}{waiting ? "Assessing…" : "Grade with GPT"}
      <kbd aria-hidden="true">{commands.assess}</kbd>
    </button>
  </div>
  <p>
    Optional · Sends this question, {coding
      ? preview && verdict === undefined
        ? "your code"
        : "your code and local test result"
      : step === 1
        ? "trace input, expected value and your answer"
        : "lesson context and your answer"} to OpenAI using your ChatGPT plan.
    {preview
      ? "Grades the code alone. You can still edit and run tests before submitting."
      : previous
        ? "Your result and review date stay unchanged."
        : "This grades your attempt."}
  </p>
  {#if answer.length > 20000}<p>
      AI reviews accept up to 20,000 characters.
    </p>{/if}
  {#if message}<p role="status">{message}</p>{/if}
</div>

<style>
  .assess {
    border-top: 1px solid var(--edge);
    margin-top: 16px;
  }
  p {
    font-size: 14px;
    margin: 8px 0;
  }
  [role="status"] {
    font-weight: 600;
    color: #78490c;
  }
</style>
