<script lang="ts">
  import { runnerOrigin } from "../lib/runtime";

  let { frame = $bindable() }: { frame: HTMLIFrameElement } = $props();
</script>

<iframe
  hidden
  title="Local Python runtime"
  src={runnerOrigin + "/frame.html"}
  bind:this={frame}
  data-loading
  onload={(event) => event.currentTarget.removeAttribute("data-loading")}
></iframe>
