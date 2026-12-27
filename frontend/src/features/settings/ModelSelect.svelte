<script module lang="ts">
  export type Model = { slug: string; display_name: string };
</script>

<script lang="ts">
  import Spinner from "../../components/Spinner.svelte";

  import { Check, ChevronDown, Sparkles } from "@lucide/svelte";
  import { tick } from "svelte";

  let {
    models,
    value,
    disabled,
    loading,
    saving,
    onchange,
  }: {
    models: Model[];
    value: string;
    disabled: boolean;
    loading: boolean;
    saving: boolean;
    onchange: (value: string) => void;
  } = $props();

  const id = $props.id();
  let expanded = $state(false);
  let cursor = $state(0);
  let root: HTMLDivElement;
  let list = $state<HTMLDivElement>();
  let search = "";
  let lastKey = 0;
  let options = $derived.by(() => {
    const items = [
      { slug: "auto", display_name: "Automatic" },
      ...models.filter((m) => m.slug !== "auto"),
    ];
    if (!items.some((m) => m.slug === value))
      items.push({ slug: value, display_name: value });
    return items;
  });
  let selected = $derived(options.findIndex((m) => m.slug === value));

  async function highlight(index: number) {
    cursor = Math.max(0, Math.min(options.length - 1, index));
    expanded = true;
    await tick();
    list?.children[cursor]?.scrollIntoView?.({ block: "nearest" });
  }

  function choose(index: number) {
    expanded = false;
    if (!disabled && options[index].slug !== value)
      onchange(options[index].slug);
  }

  function keys(event: KeyboardEvent) {
    if (disabled || event.ctrlKey || event.altKey || event.metaKey) return;
    switch (event.key) {
      case "ArrowDown":
        highlight(expanded ? cursor + 1 : selected);
        break;
      case "ArrowUp":
        highlight(expanded ? cursor - 1 : selected);
        break;
      case "Home":
        highlight(0);
        break;
      case "End":
        highlight(options.length - 1);
        break;
      case "Escape":
        if (!expanded) return;
        expanded = false;
        break;
      case "Enter":
      case " ":
        if (expanded) choose(cursor);
        else highlight(selected);
        break;
      case "Tab":
        expanded = false;
        return;
      default: {
        if (event.key.length !== 1) return;
        const now = Date.now();
        search = (now - lastKey < 650 ? search : "") + event.key.toLowerCase();
        lastKey = now;
        const index = options.findIndex((m) =>
          m.display_name.toLowerCase().startsWith(search),
        );
        if (index >= 0) highlight(index);
      }
    }
    event.preventDefault();
    event.stopPropagation();
  }
</script>

<svelte:window
  onpointerdown={(e) => {
    if (!root.contains(e.target as Node)) expanded = false;
  }}
/>
<div class="model" bind:this={root}>
  <div class="caption">
    Model
    {#if loading || saving}
      <span role="status">
        <Spinner />{saving ? "Saving…" : "Loading…"}
      </span>
    {/if}
  </div>
  <button
    class="trigger"
    type="button"
    role="combobox"
    aria-label="ChatGPT model"
    aria-expanded={expanded}
    aria-controls={id}
    aria-activedescendant={expanded ? id + "-" + cursor : undefined}
    aria-disabled={disabled}
    onkeydown={keys}
    onblur={() => (expanded = false)}
    onclick={() => {
      if (disabled) return;
      if (expanded) expanded = false;
      else highlight(selected);
    }}
  >
    <span class="value">{options[selected].display_name}</span>
    {#if value === "auto" && models.length}<span class="hint">
        {models[0].display_name}
      </span>{/if}
    <span class="arrow"><ChevronDown size={16} aria-hidden="true" /></span>
  </button>
  {#if expanded}
    <div
      class="menu"
      role="listbox"
      {id}
      aria-label="Available models"
      bind:this={list}
    >
      {#each options as item, i (item.slug)}
        <div
          role="option"
          id={id + "-" + i}
          aria-selected={i === selected}
          class={{ option: true, highlight: i === cursor }}
          onmousedown={(e) => e.preventDefault()}
          onpointermove={() => (cursor = i)}
          onclick={() => choose(i)}
          tabindex="-1"
          onkeydown={keys}
        >
          <span class="icon">
            {#if i === 0}<Sparkles size={15} aria-hidden="true" />{/if}
          </span>
          <span class="name">
            {item.display_name}
            {#if i === 0 && models.length}<span class="detail">
                Currently {models[0].display_name}
              </span>{/if}
          </span>
          {#if i === selected}<Check
              size={16}
              strokeWidth={2.5}
              aria-hidden="true"
            />{/if}
        </div>
      {/each}
    </div>
  {/if}
</div>

<style>
  .model {
    position: relative;
    min-width: 0;
  }
  .caption {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin: 0 2px 6px;
    font-size: 13px;
    font-weight: 600;
    color: var(--sub);
  }
  .caption [role="status"] {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 12px;
    font-weight: 500;
    color: var(--green);
  }
  .trigger {
    display: flex;
    align-items: center;
    gap: 8px;
    width: 100%;
    height: 42px;
    text-align: left;
    padding: 0 11px;
    font-size: 14px;
    font-weight: 600;
    background: #f8faf8;
    border: 1px solid #ceddd4;
    transition:
      background 0.15s,
      border-color 0.15s,
      box-shadow 0.15s;
  }
  .trigger:hover:not(:disabled),
  .trigger[aria-expanded="true"] {
    border-color: #6c9c87;
    background: #f2f8f4;
  }
  .trigger[aria-expanded="true"] {
    box-shadow: 0 0 0 3px #21644f12;
  }
  .trigger[aria-disabled="true"] {
    cursor: wait;
    color: var(--sub);
  }
  .value,
  .hint {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .hint,
  .detail {
    color: var(--sub);
    font-size: 12px;
    font-weight: 400;
  }
  .value:has(+ .hint) {
    flex: none;
  }
  .arrow {
    display: flex;
    margin-left: auto;
    color: var(--green);
    transition: transform 0.16s;
  }
  .trigger[aria-expanded="true"] .arrow {
    transform: rotate(180deg);
  }
  .menu {
    position: absolute;
    z-index: 2;
    inset: calc(100% + 6px) 0 auto;
    background: white;
    border: 1px solid var(--edge);
    box-shadow:
      0 12px 28px #16372720,
      0 2px 6px #16372708;
    border-radius: 12px;
    padding: 5px;
    max-height: clamp(120px, calc(100dvh - 264px), 190px);
    overflow-y: auto;
    overscroll-behavior: contain;
    scroll-padding: 5px;
    animation: reveal 0.14s ease-out;
  }
  .option {
    display: grid;
    grid-template-columns: 16px 1fr 16px;
    align-items: center;
    gap: 8px;
    min-height: 38px;
    border-radius: 8px;
    padding: 8px 9px;
    cursor: pointer;
    font-size: 14px;
    line-height: 1.35;
  }
  .option[aria-selected="true"] {
    font-weight: 600;
    color: var(--green);
    background: #ecf6ef;
  }
  .option.highlight {
    background: #f0f4f1;
  }
  .option.highlight[aria-selected="true"] {
    background: #dff0e6;
  }
  .icon {
    display: flex;
    color: var(--green);
  }
  .name {
    overflow-wrap: anywhere;
    min-width: 0;
  }
  .detail {
    display: block;
    margin-top: 2px;
  }
  @keyframes reveal {
    from {
      opacity: 0;
      transform: translateY(-4px);
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .menu {
      animation: none;
    }
    .arrow,
    .trigger {
      transition: none;
    }
  }
</style>
