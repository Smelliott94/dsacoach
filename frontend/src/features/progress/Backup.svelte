<script lang="ts">
  import Spinner from "../../components/Spinner.svelte";
  import type { StudySession } from "../../session.svelte";
  let { session }: { session: StudySession } = $props();
</script>

<div>
  {#if session.backupTask}<span role="status">
      <Spinner />
      {session.backupTask}
    </span>{/if}
  <button disabled={!!session.backupTask} onclick={session.download}>
    Export
  </button>
  <button
    disabled={!!session.backupTask}
    onclick={() => document.getElementById("file")?.click()}
  >
    Restore
  </button><input
    hidden
    id="file"
    type="file"
    accept=".json"
    onchange={(e) => session.restore(e.currentTarget.files?.[0])}
  />
</div>
