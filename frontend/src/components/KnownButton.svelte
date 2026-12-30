<script lang="ts">
  import type { StudySession } from "../session.svelte";
  let { index, session }: { index: number; session: StudySession } = $props();
</script>

<button
  disabled={session.busy}
  onclick={() => session.progress.toggleKnown(index)}
  title={session.progress.known.includes(index)
    ? "Include this concept in practice again"
    : "Skip all exercises for this concept in scheduled practice and challenges"}
>
  {session.progress.known.includes(index) ? "Resume reviews" : "Mark as known"}
</button>
