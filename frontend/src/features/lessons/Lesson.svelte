<script lang="ts">
  import Concept from "../../components/Concept.svelte";
  import KnownButton from "../../components/KnownButton.svelte";
  import WorkedExamples from "../../components/WorkedExamples.svelte";
  import Trace from "../practice/Trace.svelte";
  import type { StudySession } from "../../session.svelte";
  let { session }: { session: StudySession } = $props();
  const position = $derived(
    session.progress.course.findIndex((u) => u.id === session.navigation.id),
  );
</script>

<header>
  <small>
    PHASE {session.progress.phases.indexOf(session.practice.unit.phase) + 1} · {session.practice.unit.phase}
  </small><button onclick={() => session.navigation.go("Roadmap")}>All topics</button>
</header>
<header>
  <h1><Concept id={session.navigation.id} />{session.practice.unit.title}</h1>
  <KnownButton index={session.navigation.id} {session} />
</header>
{#if session.practice.unit.prerequisite !== null}<p>
    Suggested preparation · {session.progress.byId[session.practice.unit.prerequisite].title}
  </p>{/if}
<section>
  <p>{session.practice.unit.lesson}</p>
  <strong>{session.practice.unit.cost}</strong>
  <h3>Try it in Python</h3>
  <p>{session.practice.unit.base.prompt}</p>
  <WorkedExamples task={session.practice.unit.base} />
  {#key session.navigation.id}<Trace problem={session.practice.unit.base} />{/key}
  <button class="primary" onclick={() => session.navigation.go("Practice", session.navigation.id, 0)}>
    Test my recall →
  </button>
</section>
<div class="actions">
  <button
    data-key="previous"
    disabled={position === 0}
    onclick={() => session.navigation.go("Lessons", session.progress.course[position - 1].id, 0)}
  >
    ← Previous lesson <kbd aria-hidden="true">[</kbd>
  </button><button
    data-key="next"
    disabled={position === session.progress.course.length - 1}
    onclick={() => session.navigation.go("Lessons", session.progress.course[position + 1].id, 0)}
  >
    Next lesson → <kbd aria-hidden="true">]</kbd>
  </button>
</div>
