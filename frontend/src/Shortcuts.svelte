<script lang="ts">
  import { Keyboard } from "@lucide/svelte";
  import { onMount } from "svelte";
  import { mod, commands, destinations, keyboard } from "./shortcuts";
  let { nav }: { nav: string[] } = $props();
  let dialog: HTMLDialogElement;
  let search: HTMLInputElement;
  let query = $state("");
  const entries = $derived([
    [commands.submit, "Submit locally, run tests or continue after grading"],
    [commands.submit, "Save note in the journal"],
    [commands.assess, "Grade with AI when available"],
    [
      mod === "⌘" ? "⌘ Space / Ctrl Space" : "Ctrl Space",
      "Show Python suggestions",
    ],
    ["Tab / Shift Tab", "Next or previous suggestion"],
    ["Enter / Esc", "Accept or dismiss suggestion"],
    ["Tab / Shift Tab", "Indent or outdent Python"],
    [commands.format, "Format Python with Ruff"],
    [commands.hint, "Reveal next hint"],
    ["1–4", "Select a recognition answer"],
    ...nav.map((name, i) => [
      "G " + destinations[i].toUpperCase(),
      "Go to " + name,
    ]),
    ["Enter", "Start or resume from Today"],
    ["[ / ]", "Previous or next lesson or practice stage"],
    ["/", "Search journal on Progress"],
    ["Space", "Play or pause walkthrough"],
    ["← / →", "Previous or next walkthrough step"],
    ["R", "Reset walkthrough"],
    ["Esc", "Leave editor or close dialog"],
    ["?", "Show keyboard shortcuts"],
  ]);
  function open() {
    query = "";
    dialog.showModal();
    search.focus();
  }
  onMount(() => keyboard(open));
</script>

<button
  class="help"
  onclick={open}
  aria-label="Shortcuts"
  title="Keyboard shortcuts (?)"
>
  <Keyboard size={20} aria-hidden="true" /> <span>Shortcuts</span>
</button>
<dialog bind:this={dialog} aria-labelledby="shortcut-title">
  <header>
    <h2 id="shortcut-title">Keyboard shortcuts</h2>
    <button onclick={() => dialog.close()}>Close</button>
  </header>
  <input
    bind:this={search}
    aria-label="Search shortcuts"
    placeholder="Search shortcuts…"
    bind:value={query}
  />
  <p>
    Press G then a letter to navigate. Press Esc to leave a text field first.
  </p>
  {#each entries.filter((row) => row
      .join(" ")
      .toLowerCase()
      .includes(query.trim().toLowerCase())) as [keys, action]}
    <div>{action}<kbd>{keys}</kbd></div>
  {:else}
    <p>No matching shortcuts.</p>
  {/each}
</dialog>

<style>
  .help {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    border: 0;
    padding: 0 10px;
    height: 40px;
    color: var(--sub);
  }
  dialog {
    width: min(520px, 94vw);
    max-height: 80vh;
    border: 1px solid var(--edge);
    border-radius: 18px;
    padding: 22px;
    color: inherit;
  }
  dialog::backdrop {
    background: #10291f66;
  }
  input {
    width: 100%;
    margin: 12px 0;
  }
  p {
    color: var(--sub);
    margin-bottom: 12px;
    font-size: 14px;
  }
  div {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 9px 0;
    border-top: 1px solid var(--edge);
    font-size: 15px;
  }
  @media (max-width: 660px) {
    .help span {
      display: none;
    }
  }
</style>
