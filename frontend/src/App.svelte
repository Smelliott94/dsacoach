<script lang="ts">
  import { runnerOrigin } from "./lib/runtime";
  import Header from "./layout/Header.svelte";
  import Sidebar from "./layout/Sidebar.svelte";
  import Spinner from "./components/Spinner.svelte";
  import Today from "./features/today/Today.svelte";
  import Roadmap from "./features/roadmap/Roadmap.svelte";
  import Lesson from "./features/lessons/Lesson.svelte";
  import Progress from "./features/progress/Progress.svelte";
  import InterviewRoom from "./features/interview/InterviewRoom.svelte";
  import Practice from "./features/practice/Practice.svelte";
  import { StudySession } from "./session.svelte";
  const session = new StudySession();
  session.mount();
</script>

<iframe
  hidden
  title="Local Python runtime"
  src={runnerOrigin + "/frame.html"}
  bind:this={session.frame}
></iframe>
<Header {session} /><Sidebar {session} />
<main>
  {#if session.notice}<p role="alert">{session.notice}</p>{/if}
  {#if !session.course.length}
    {#if session.notice}
      <h2>Couldn’t open your workspace</h2>
      <p>Check that DSA Coach is running and can access your progress.</p>
      <button onclick={() => window.location.reload()}>Try again</button>
    {:else}
      <h2>
        <Spinner />Opening your workspace…
      </h2>
    {/if}
  {:else if session.page === "Today"}
    <Today {session} />
  {:else if session.page === "Roadmap"}
    <Roadmap {session} />
  {:else if session.page === "Lessons"}
    <Lesson {session} />
  {:else if session.page === "Progress"}
    <Progress {session} />
  {:else if session.page === "Interview"}
    <InterviewRoom
      course={session.course}
      events={session.events}
      interviews={session.interviews}
      frame={session.frame}
      persist={session.persist}
      bind:busy={session.busy}
      now={session.now}
    />
  {:else}
    <Practice {session} />
  {/if}
</main>
