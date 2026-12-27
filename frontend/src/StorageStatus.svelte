<script lang="ts">
  import { Database, RefreshCw } from "@lucide/svelte";
  import { onDestroy } from "svelte";

  type StorageDetails = {
    engine: string;
    database: string;
    host?: string | null;
    connected: boolean;
    latencyMs?: number;
    events?: number;
    study?: number;
    known?: number;
  };

  let { remote }: { remote: boolean } = $props();

  let open = $state(false);
  let loading = $state(false);
  let details = $state<StorageDetails | null>(null);
  let error = $state("");
  let trigger = $state<HTMLButtonElement>();
  let wrapper = $state<HTMLDivElement>();
  let position = $state<{ left: number; bottom: number }>({
    left: 16,
    bottom: 64,
  });
  let hideTimer: ReturnType<typeof setTimeout> | undefined;
  let lastChecked = 0;

  function place() {
    if (!trigger) return;
    const rect = trigger.getBoundingClientRect();
    const maxLeft = Math.max(12, window.innerWidth - 292);
    position = {
      left: Math.min(Math.max(12, rect.left), maxLeft),
      bottom: Math.max(12, window.innerHeight - rect.top + 8),
    };
  }

  async function probe(force = false) {
    if (loading) return;
    if (!force && details && Date.now() - lastChecked < 10_000) return;
    loading = true;
    error = "";
    try {
      const response = await fetch("/api/storage/status", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      if (!response.ok) throw new Error();
      details = await response.json();
      lastChecked = Date.now();
    } catch {
      details = null;
      error = "Could not check storage status.";
    } finally {
      loading = false;
    }
  }

  function cancelHide() {
    if (hideTimer) {
      clearTimeout(hideTimer);
      hideTimer = undefined;
    }
  }

  function show() {
    cancelHide();
    place();
    open = true;
    probe();
  }

  function scheduleHide() {
    if (hideTimer) clearTimeout(hideTimer);
    hideTimer = setTimeout(() => {
      open = false;
    }, 180);
  }

  function onKeyDown(event: KeyboardEvent) {
    if (open && event.key === "Escape") open = false;
  }

  $effect(() => {
    const node = wrapper;
    if (!node) return;
    const onFocusOut = (event: FocusEvent) => {
      if (!node.contains(event.relatedTarget as Node | null)) {
        open = false;
      }
    };
    node.addEventListener("mouseenter", show);
    node.addEventListener("mouseleave", scheduleHide);
    node.addEventListener("focusin", show);
    node.addEventListener("focusout", onFocusOut);
    return () => {
      node.removeEventListener("mouseenter", show);
      node.removeEventListener("mouseleave", scheduleHide);
      node.removeEventListener("focusin", show);
      node.removeEventListener("focusout", onFocusOut);
    };
  });

  onDestroy(() => {
    cancelHide();
  });
</script>

<svelte:window onkeydown={onKeyDown} />

<div
  class="storage"
  bind:this={wrapper}
  role="group"
  aria-label="Storage status"
>
  <button
    class="trigger"
    type="button"
    bind:this={trigger}
    aria-expanded={open}
    aria-controls="storage-details"
    onmouseenter={show}
    onmouseleave={scheduleHide}
    onclick={() => (open ? (open = false) : show())}
  >
    <span class="dot"></span>
    {remote ? "Saved to Turso" : "Saved locally"}
  </button>

  {#if open}
    <div
      id="storage-details"
      class="popover"
      role="status"
      aria-live="polite"
      style={`left:${position.left}px;bottom:${position.bottom}px`}
    >
      <div class="head">
        <span class="title">
          <Database size={14} aria-hidden="true" />
          {details?.engine ?? (remote ? "Turso" : "SQLite")}
        </span>
        <button
          class="refresh"
          type="button"
          aria-label="Refresh storage status"
          disabled={loading}
          onclick={() => probe(true)}
        >
          {#if loading}
            <span class="spinner" aria-hidden="true"></span>
          {:else}
            <RefreshCw size={13} aria-hidden="true" />
          {/if}
        </button>
      </div>

      {#if loading && !details}
        <p class="loading">
          <span class="spinner" aria-hidden="true"></span>
          Checking connection…
        </p>
      {:else if error}
        <p class="err">{error}</p>
      {:else if details}
        <div class="status-line">
          <span class={{ pill: true, ok: details.connected }}>
            {details.connected ? "Connected" : "Unavailable"}
          </span>
          {#if details.connected && details.latencyMs !== undefined}
            <span class="latency">{details.latencyMs} ms</span>
          {/if}
        </div>
        <dl>
          <dt>Database</dt>
          <dd title={details.database}>{details.database}</dd>
          {#if details.host}
            <dt>Host</dt>
            <dd title={details.host}>{details.host}</dd>
          {/if}
          {#if details.connected}
            <dt>Attempts</dt>
            <dd>{details.events ?? 0}</dd>
            <dt>Cards / interviews</dt>
            <dd>{details.study ?? 0}</dd>
            <dt>Known concepts</dt>
            <dd>{details.known ?? 0}</dd>
          {/if}
        </dl>
      {/if}
    </div>
  {/if}
</div>

<style>
  .storage {
    display: inline-block;
    max-width: 100%;
  }
  .trigger {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    border: 0;
    background: transparent;
    padding: 4px 6px;
    margin: -4px -6px;
    border-radius: 8px;
    color: inherit;
    font: inherit;
    font-weight: 500;
    cursor: pointer;
  }
  .trigger:hover,
  .trigger:focus-visible {
    background: #eef4f0;
    color: var(--ink);
  }
  .popover {
    position: fixed;
    z-index: 70;
    width: 280px;
    max-width: calc(100vw - 24px);
    background: #fff;
    border: 1px solid var(--edge);
    border-radius: 14px;
    padding: 12px 14px;
    box-shadow: 0 14px 36px rgba(17, 36, 26, 0.14);
    color: var(--ink);
    font-size: 13px;
    line-height: 1.4;
  }
  .head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--edge);
    margin-bottom: 8px;
  }
  .title {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-weight: 650;
  }
  .refresh {
    display: inline-grid;
    place-items: center;
    width: 26px;
    height: 26px;
    padding: 0;
    border: 0;
    border-radius: 7px;
    background: transparent;
    color: var(--sub);
  }
  .refresh:hover:not(:disabled) {
    background: #eef4f0;
    color: var(--ink);
  }
  .refresh :global(.spinner) {
    margin: 0;
  }
  .status-line {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 8px;
  }
  .pill {
    display: inline-flex;
    align-items: center;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
    background: #fae8e8;
    color: #8b2d2d;
  }
  .pill.ok {
    background: #e1f2e9;
    color: #21644f;
  }
  .latency {
    font-size: 12px;
    color: var(--sub);
    font-variant-numeric: tabular-nums;
  }
  dl {
    display: grid;
    grid-template-columns: auto 1fr;
    gap: 4px 12px;
    margin: 0;
  }
  dt {
    color: var(--sub);
    white-space: nowrap;
  }
  dd {
    margin: 0;
    text-align: right;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
  }
  .loading {
    display: flex;
    align-items: center;
    margin: 4px 0;
    color: var(--sub);
  }
  .err {
    margin: 4px 0;
    color: #8b2d2d;
  }
</style>
