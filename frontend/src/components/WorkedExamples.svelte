<script lang="ts">
  import { py, type Problem } from "../lib/model";
  let { task }: { task: Problem } = $props();
</script>

<div class="test-examples">
  <strong>Worked examples</strong>
  {#each task.tests.slice(0, 3) as [, expected], i}
    <div class="worked-case">
      <pre>{task.calls[i]} → {py(expected)}</pre>
      {#if task.exampleNotes?.[i]}<p>{task.exampleNotes[i]}</p>{/if}
    </div>
  {/each}
</div>

<style>
  .test-examples {
    margin: 16px 0;
    font-size: 14px;
  }
  .worked-case {
    background: #f3f6f4;
    border-radius: 10px;
    padding: 12px 16px;
    margin-top: 8px;
  }
  .worked-case pre {
    margin: 0;
    padding: 0;
    font-weight: 600;
  }
  .worked-case p {
    margin: 4px 0 0;
  }
</style>
