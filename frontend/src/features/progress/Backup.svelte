<script lang="ts">
  import Spinner from "../../components/Spinner.svelte";
  import type { StudySession } from "../../session.svelte";
  let { session }: { session: StudySession } = $props();
</script>

<div>
  {#if session.backup.backupTask}<span role="status">
      <Spinner />
      {session.backup.backupTask}
    </span>{/if}
  <button disabled={!!session.backup.backupTask} onclick={session.backup.download}>
    Export
  </button>
  <button
    disabled={!!session.backup.backupTask}
    onclick={() => document.getElementById("file")?.click()}
  >
    Restore
  </button><input
    hidden
    id="file"
    type="file"
    accept=".json"
    onchange={(e) => session.backup.restore(e.currentTarget.files?.[0])}
  />
</div>
