<script lang="ts">
  import { success } from "../../lib/study";
  import { skills } from "../../lib/model";
  import Backup from "./Backup.svelte";
  import Concept from "../../components/Concept.svelte";
  import ReviewCalendar from "./ReviewCalendar.svelte";
  import Journal from "./Journal.svelte";
  import type { StudySession } from "../../session.svelte";
  let { session }: { session: StudySession } = $props();
  let weaknesses = $derived.by(() => {
    const counts = new Map<string, number>();
    for (const e of session.events) {
      const w = e.assessment?.weakness;
      if (w && w !== "none") counts.set(w, (counts.get(w) ?? 0) + 1);
    }
    return [...counts].sort((a, b) => b[1] - a[1]);
  });
  let confusions = $derived.by(() => {
    const counts = new Map<string, number>();
    for (const e of session.events)
      if (
        e.step === 3 &&
        e.answer.includes(" — ") &&
        e.result === "miss" &&
        e.answer.split(" — ")[0] !== session.lessonTitle(e.unit)
      ) {
        const label =
          session.lessonTitle(e.unit) +
          " mistaken for " +
          e.answer.split(" — ")[0];
        counts.set(label, (counts.get(label) ?? 0) + 1);
      }
    return [...counts].sort((a, b) => b[1] - a[1]);
  });
  const results = $derived(
    [...new Set(skills)].map((skill) => {
      const attempts = session.events.filter(
        (e) =>
          e.result !== "note" && !e.practiceOnly && skills[e.step] === skill,
      );
      return {
        skill,
        total: attempts.length,
        passed: attempts.filter((e) => e.result === "pass").length,
      };
    }),
  );
</script>

<header>
  <h1>{session.page}</h1>
  <Backup {session} />
</header>
<section>
  <h2>Interview readiness</h2>
  {#if session.readinessStats.recent.length}<strong>
      {Math.round(
        (100 * session.readinessStats.passed) /
          session.readinessStats.recent.length,
      )}% · {session.readinessStats.passed} of {session.readinessStats.recent
        .length} independent solutions
    </strong>
    <p>
      {session.readinessStats.topics} topics · Last 20 graded first attempts, including
      give-ups.
    </p>
    {#each session.course as topic}
      {#if session.readinessStats.recent.some((i) => i.unit === topic.id)}
        <div class="interview-row">
          <Concept id={topic.id} />{topic.title}
          <strong>
            {session.readinessStats.recent.filter(
              (i) => i.unit === topic.id && success(i.attempts[0]),
            ).length} / {session.readinessStats.recent.filter(
              (i) => i.unit === topic.id,
            ).length}
          </strong>
        </div>
      {/if}
    {/each}
  {:else}<p>Complete a fresh interview to see your score.</p>{/if}
  <button onclick={() => session.go("Interview")}>Interview practice</button>
</section>
<h2>Review schedule</h2>
<ReviewCalendar
  reviews={session.plan.reviews}
  course={session.course}
  now={session.now}
  open={(topic, stage) => session.go("Practice", topic, stage)}
/>
<section>
  <h2>Independent recall</h2>
  {#each results as { skill, total, passed }}
    <p>
      {skill} · {passed} /
      {total} attempts
    </p>
    <progress max={total || 1} value={passed}></progress>
  {/each}
  <p>
    {session.plan.mastered} concepts mastered after a 30-day recall check on every
    exercise.
  </p>
</section>
{#if confusions.length}<h2>Patterns to compare</h2>
  <section>
    {#each confusions as [label, count]}<p>{label} · {count}×</p>{/each}
  </section>{/if}
{#if weaknesses.length}<h2>AI review themes</h2>
  <section>
    {#each weaknesses as [label, count]}<p>
        {label} · {count}
        {count === 1 ? "assessment" : "assessments"}
      </p>{/each}
  </section>{/if}
<Journal {session} />
