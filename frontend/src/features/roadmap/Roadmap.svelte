<script lang="ts">
  import { Check, Circle, ChevronRight } from "@lucide/svelte";
  import { steps } from "../../lib/model";
  import Concept from "../../components/Concept.svelte";
  import type { StudySession } from "../../session.svelte";
  let { session }: { session: StudySession } = $props();
  let finished = $derived(
    session.progress.plan.all.flat().filter((s) => s.passed).length,
  );
</script>

<h1>{session.navigation.page}</h1>
<p>
  <strong>
    {finished} of {session.progress.course.length * steps.length} exercises passed independently.
  </strong>
  A check means your latest attempt at that exercise was an independent pass.
  {#if session.progress.known.length}Known concepts skip scheduled reviews and keep their
    results.{/if}
</p>
<progress
  aria-label="Exercises passed independently"
  max={session.progress.course.length * steps.length}
  value={finished}
></progress>
{#each session.progress.phases as phase, j}
  <h2 class="phase"><small>Phase {j + 1}</small>{phase}</h2>
  <section class="rows roadmap">
    {#each session.progress.course as u}{#if u.phase === phase}
        <button onclick={() => session.navigation.go("Lessons", u.id, 0)}>
          <Concept id={u.id} />
          <div class="concept">
            <div>{u.title}{session.progress.known.includes(u.id) ? " · Known" : ""}</div>
            <div class="exercises">
              {#each steps as name, index}
                <em class={{ passed: session.progress.plan.byId[u.id][index].passed }}>
                  {#if session.progress.plan.byId[u.id][index].passed}
                    <Check size={14} aria-hidden="true" />
                  {:else}
                    <Circle size={11} aria-hidden="true" />
                  {/if}
                  {name}
                </em>
              {/each}
            </div>
          </div>
          <span>
            {session.progress.plan.byId[u.id].filter((s) => s.passed).length} of {steps.length}
            exercises passed <ChevronRight size={16} aria-hidden="true" />
          </span>
        </button>
      {/if}{/each}
  </section>
{/each}
