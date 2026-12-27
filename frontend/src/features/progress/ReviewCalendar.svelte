<script lang="ts">
  import Concept from "../../components/Concept.svelte";
  import { steps, type Unit } from "../../lib/model";

  type Review = { unit: number; step: number; due: number };
  let {
    reviews,
    course,
    now,
    open,
  }: {
    reviews: Review[];
    course: Unit[];
    now: number;
    open: (unit: number, step: number) => void;
  } = $props();

  function midnight(time: number) {
    return new Date(time).setHours(0, 0, 0, 0);
  }
  function count(n: number) {
    return n === 1 ? "1 review" : n + " reviews";
  }
  const monthLabel = new Intl.DateTimeFormat(undefined, {
    month: "long",
    year: "numeric",
  });
  const dateLabel = new Intl.DateTimeFormat(undefined, {
    weekday: "short",
    day: "numeric",
    month: "long",
  });
  const timeLabel = new Intl.DateTimeFormat(undefined, {
    hour: "numeric",
    minute: "2-digit",
  });

  let today = $derived(midnight(now));
  let due = $derived(reviews.filter((r) => r.due <= now));
  let byDay = $derived.by(() => {
    const groups = new Map<number, Review[]>();
    for (const review of reviews) {
      const key = midnight(review.due);
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key)!.push(review);
    }
    return groups;
  });
  // Start with outstanding work, or the next scheduled day.
  let selection = $state<number | "due" | undefined>();
  let showDue = $derived(
    selection === "due" || (selection === undefined && due.length > 0),
  );
  let selected = $derived(
    typeof selection === "number"
      ? selection
      : showDue
        ? today
        : midnight(reviews[0]?.due ?? now),
  );
  let agenda = $derived(showDue ? due : (byDay.get(selected) ?? []));
  let month = $derived(new Date(selected));
  function shift(delta: number) {
    selection = new Date(
      month.getFullYear(),
      month.getMonth() + delta,
      1,
    ).getTime();
  }
  let days = $derived.by(() => {
    const y = month.getFullYear(),
      m = month.getMonth();
    return Array.from({ length: new Date(y, m + 1, 0).getDate() }, (_, i) => {
      const date = new Date(y, m, i + 1);
      const key = date.getTime();
      return { date, key, n: byDay.get(key)?.length ?? 0 };
    });
  });
</script>

<section class="schedule" aria-label="Review schedule">
  <div class="calendar">
    <header>
      <h3 aria-live="polite">{monthLabel.format(month)}</h3>
      <div class="controls">
        <button aria-label="Previous month" onclick={() => shift(-1)}>‹</button>
        <button onclick={() => (selection = today)}>Today</button>
        <button aria-label="Next month" onclick={() => shift(1)}>›</button>
      </div>
    </header>
    <div class="grid">
      {#each ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] as label}
        <span>{label}</span>
      {/each}
      {#each days as { date, key, n }, i}
        <button
          style:grid-column={i === 0
            ? ((date.getDay() + 6) % 7) + 1
            : undefined}
          class={{ scheduled: n > 0 }}
          aria-label={dateLabel.format(date) + ", " + count(n)}
          aria-current={key === today ? "date" : undefined}
          aria-pressed={!showDue && key === selected}
          onclick={() => (selection = key)}
        >
          {i + 1}
          {#if n}<b>{n}</b>{/if}
        </button>
      {/each}
    </div>
    <div class="legend">
      <b aria-hidden="true">#</b> Reviews scheduled per day
    </div>
  </div>
  <div class="agenda">
    <div class="switches">
      <button aria-pressed={showDue} onclick={() => (selection = "due")}>
        Due now · {due.length}
      </button>
      {#if reviews.length}
        <button onclick={() => (selection = midnight(reviews[0].due))}>
          Earliest review
        </button>
      {/if}
    </div>
    <h3 aria-live="polite">
      {showDue ? "Ready to review" : dateLabel.format(selected)}
    </h3>
    {#each agenda as review}
      <button class="item" onclick={() => open(review.unit, review.step)}>
        <span>
          {#if review.step !== 3}<Concept id={review.unit} />{/if}
          {review.step === 3
            ? "Mystery pattern"
            : course.find((u) => u.id === review.unit)?.title}
          <em>
            {steps[review.step]} · {review.due <= now
              ? midnight(review.due) < today
                ? "Overdue · " + dateLabel.format(review.due)
                : "Due now"
              : timeLabel.format(review.due)}
          </em>
        </span>›
      </button>
    {:else}
      <p>
        {!reviews.length
          ? "Complete an exercise to schedule your first review."
          : showDue
            ? "You're caught up. Choose a highlighted day to see upcoming reviews."
            : "No reviews scheduled for this day."}
      </p>
    {/each}
  </div>
</section>

<style>
  .schedule {
    display: grid;
    grid-template-columns: 1.35fr 1fr;
    padding: 0;
    overflow: hidden;
    container-type: inline-size;
  }
  .calendar,
  .agenda {
    padding: 24px;
    min-width: 0;
  }
  .agenda {
    background: #f2f7f3;
    border-left: 1px solid var(--edge);
    max-height: 540px;
    overflow: auto;
  }
  h3 {
    margin: 0;
    font-size: 19px;
  }
  header {
    gap: 8px;
    margin-bottom: 18px;
  }
  .controls,
  .switches,
  .legend {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }
  .controls button,
  .switches button {
    padding: 6px 10px;
    font-size: 13px;
    min-height: 34px;
  }
  .controls button[aria-label] {
    font-size: 21px;
    line-height: 1;
    width: 34px;
    padding: 0;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    gap: 5px;
    text-align: center;
  }
  .grid span,
  .legend,
  em {
    color: var(--sub);
    font-size: 13px;
    font-style: normal;
  }
  .grid span {
    font-weight: 600;
    margin-bottom: 5px;
  }
  .grid button {
    padding: 3px 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 2px;
    height: 54px;
    border-color: transparent;
  }
  .grid button.scheduled {
    background: #e2f2e9;
    color: var(--green);
  }
  .grid button[aria-current] {
    border: 2px solid var(--green);
  }
  .schedule button[aria-pressed="true"] {
    background: var(--green);
    color: white;
  }
  b {
    background: #b7e3cb;
    color: #124d38;
    min-width: 20px;
    padding: 0 4px;
    border-radius: 10px;
    font-size: 11px;
    line-height: 16px;
    text-align: center;
  }
  .legend {
    margin-top: 16px;
  }
  .agenda h3 {
    margin: 22px 0 14px;
  }
  .item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    text-align: left;
    width: 100%;
    margin-bottom: 8px;
    padding: 12px 14px;
    font-size: 16px;
  }
  em {
    display: block;
    font-weight: 400;
    margin-top: 3px;
  }
  @media (max-width: 1100px) {
    .schedule {
      grid-template-columns: 1fr;
    }
    .agenda {
      border-left: 0;
      border-top: 1px solid var(--edge);
    }
  }
  @container (max-width:500px) {
    .calendar,
    .agenda {
      padding: 14px;
    }
    .grid {
      gap: 2px;
    }
    .grid span {
      font-size: 11px;
    }
    h3 {
      font-size: 17px;
    }
  }
</style>
