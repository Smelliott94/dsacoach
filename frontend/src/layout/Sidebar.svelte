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
        class={{ active: session.navigation.page === name }}
        aria-current={session.navigation.page === name ? "page" : undefined}
        disabled={session.busy || !session.progress.course.length}
        data-key={"go-" + key}
        onclick={() => session.navigation.navigate(name)}
      >
        <Icon size={20} strokeWidth={1.85} aria-hidden="true" />
        {name}<kbd aria-hidden="true">G {key.toUpperCase()}</kbd>
      </button>
    {/each}
  </nav>
  <footer>
    {#if session.progress.course.length}
      <StorageStatus remote={session.progress.remote} />
    {/if}
  </footer>
</aside>
