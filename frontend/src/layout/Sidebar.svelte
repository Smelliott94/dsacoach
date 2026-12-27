<script lang="ts">
  import { navigation } from "./navigation";
  import StorageStatus from "../features/settings/StorageStatus.svelte";
  import type { StudySession } from "../session.svelte";
  let { session }: { session: StudySession } = $props();
</script>

<aside>
  <nav aria-label="Main">
    {#each navigation as { icon: Icon, name, key }}
      <button
        class={{ active: session.page === name }}
        aria-current={session.page === name ? "page" : undefined}
        disabled={session.busy || !session.course.length}
        data-key={"go-" + key}
        onclick={() => session.navigate(name)}
      >
        <Icon size={20} strokeWidth={1.85} aria-hidden="true" />
        {name}<kbd aria-hidden="true">G {key.toUpperCase()}</kbd>
      </button>
    {/each}
  </nav>
  <footer>
    {#if session.course.length}
      <StorageStatus remote={session.remote} />
    {/if}
  </footer>
</aside>
