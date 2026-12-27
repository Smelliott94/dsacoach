<script lang="ts">
  import Concept from "../../components/Concept.svelte";
  import KnownButton from "../../components/KnownButton.svelte";
  import WorkedExamples from "../../components/WorkedExamples.svelte";
  import Trace from "../practice/Trace.svelte";
  import type { StudySession } from "../../session.svelte";
  let { session }: { session: StudySession } = $props();
  const position = $derived(
    session.course.findIndex((u) => u.id === session.id),
  );
</script>

<header>
  <small>
    PHASE {session.phases.indexOf(session.unit.phase) + 1} · {session.unit.phase}
  </small><button onclick={() => session.go("Roadmap")}>All topics</button>
</header>
<header>
  <h1><Concept id={session.id} />{session.unit.title}</h1>
  <KnownButton index={session.id} {session} />
</header>
{#if session.unit.prerequisite !== null}<p>
    Suggested preparation · {session.byId[session.unit.prerequisite].title}
  </p>{/if}
<section>
  <p>{session.unit.lesson}</p>
  <strong>{session.unit.cost}</strong>
  <h3>Try it in Python</h3>
  <p>{session.unit.base.prompt}</p>
  <WorkedExamples task={session.unit.base} />
  {#key session.id}<Trace problem={session.unit.base} />{/key}
  <button class="primary" onclick={() => session.go("Practice", session.id, 0)}>
    Test my recall →
  </button>
</section>
<div class="actions">
  <button
    data-key="previous"
    disabled={position === 0}
    onclick={() => session.go("Lessons", session.course[position - 1].id, 0)}
  >
    ← Previous lesson <kbd aria-hidden="true">[</kbd>
  </button><button
    data-key="next"
    disabled={position === session.course.length - 1}
    onclick={() => session.go("Lessons", session.course[position + 1].id, 0)}
  >
    Next lesson → <kbd aria-hidden="true">]</kbd>
  </button>
</div>
