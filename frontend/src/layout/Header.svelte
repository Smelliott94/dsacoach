<script lang="ts">
  import Shortcuts from "./Shortcuts.svelte";
  import ChatGPT from "../features/settings/ChatGPT.svelte";
  import type { StudySession } from "../session.svelte";
  let { session }: { session: StudySession } = $props();
</script>

<div class="topbar">
  <div class="brand">
    <svg viewBox="0 0 40 40" width="38" aria-hidden="true">
      <rect width="40" height="40" rx="12" fill="#21644f" /><path
        d="M8 28 18 10l5 9 3-5 7 14H8"
        stroke="white"
        stroke-width="2.5"
        stroke-linejoin="round"
        fill="none"
      /><circle cx="30" cy="8" r="3" fill="#ffc568" />
    </svg><span>DSA Coach</span>
  </div>
  {#if session.busy || session.backup.backupTask || (!session.progress.course.length && !session.notice)}
    <div class="loading-rail" aria-hidden="true"></div>
  {/if}
  <Shortcuts />
  <ChatGPT />
</div>
