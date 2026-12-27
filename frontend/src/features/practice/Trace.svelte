<script lang="ts">
  import { onDestroy } from "svelte";
  import { type Problem } from "../../lib/model";
  let { problem }: { problem: Problem } = $props();
  let i = $state(0),
    playing = $state(false);
  let frame = $derived(problem.frames[i]);
  let timer: ReturnType<typeof setInterval>;
  function stop() {
    clearInterval(timer);
    playing = false;
  }
  function play() {
    if (playing) return stop();
    if (i === problem.frames.length - 1) i = 0;
    playing = true;
    timer = setInterval(() => {
      if (++i >= problem.frames.length - 1) stop();
    }, 900);
  }
  onDestroy(stop);
</script>

<div class="example">
  <small>PYTHON WALKTHROUGH · {i + 1} / {problem.frames.length}</small>
  <div class="trace-call">Tracing <code>{problem.calls[0]}</code></div>
  <pre>{#each problem.code.trimEnd().split("\n") as line, j}<span
        class={j + 1 === frame.line ? "lit" : ""}>{line}</span
      >{/each}</pre>
  {#each Object.entries(frame.cells) as [name, values]}
    <svg
      viewBox={"0 0 " + (70 + values.length * 50) + " 62"}
      width={70 + values.length * 50}
      style="max-width:100%;display:block"
      role="img"
      aria-label={name + " " + values.join(", ")}
    >
      <text x="4" y="29" fill="#19644c" font-size="14">{name}</text>
      {#each values as val, j}
        <g transform={"translate(" + (60 + 50 * j) + " 4)"}>
          <rect
            width="46"
            height="36"
            rx="7"
            fill={i && problem.frames[i - 1].cells[name]?.[j] !== val
              ? "#ffdf91"
              : "#deeee4"}
          />
          <text x="23" text-anchor="middle" y="23" font-size="13">
            {val.slice(0, 6)}
          </text>
          <text
            x="23"
            y="51"
            text-anchor="middle"
            fill="#537365"
            font-size="11"
          >
            {j}
          </text>
        </g>
      {/each}
    </svg>
  {/each}
  <div class="vars">
    {#each Object.entries(frame.state) as [k, v]}<code>{k} = {v}</code>{/each}
  </div>
  <button
    data-key="reset"
    onclick={() => {
      stop();
      i = 0;
    }}
  >
    Reset <kbd aria-hidden="true">R</kbd>
  </button>
  <button
    data-key="back"
    disabled={!i}
    onclick={() => {
      stop();
      i--;
    }}
  >
    Back <kbd aria-hidden="true">←</kbd>
  </button>
  <button data-key="play" onclick={play}>
    {playing ? "Pause" : "Play"} <kbd aria-hidden="true">Space</kbd>
  </button>
  <button
    data-key="step"
    disabled={i === problem.frames.length - 1}
    onclick={() => {
      stop();
      i++;
    }}
  >
    Step → <kbd aria-hidden="true">→</kbd>
  </button>
</div>

<style>
  .trace-call {
    margin: 12px 0;
    font-size: 14px;
    line-height: 1.6;
    overflow-wrap: anywhere;
  }
  .trace-call code {
    padding: 2px 5px;
  }
  span {
    display: block;
    padding: 1px 6px;
  }
  .lit {
    background: #ffdf91;
    color: #302410;
  }
  .vars {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    margin: 12px 0;
  }
  code {
    background: #e2eee3;
    padding: 7px;
    border-radius: 6px;
    overflow-wrap: anywhere;
  }
</style>
