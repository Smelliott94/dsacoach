<script lang="ts">
  import {
    User,
    ChevronDown,
    LogOut,
    RefreshCw,
    ExternalLink,
    Check,
    Plus,
    X,
  } from "@lucide/svelte";
  import ModelSelect from "./ModelSelect.svelte";
  import { onMount } from "svelte";

  type Account = {
    id: string;
    label: string;
    email?: string | null;
    connected: boolean;
    planEnabled: boolean;
  };
  type Model = {
    slug: string;
    display_name: string;
  };
  type Status = {
    active?: string | null;
    selected?: string | null;
    model?: string;
    revision?: number;
    accounts?: Account[];
  };

  let open = $state(false);
  let loading = $state(false);
  let working = $state(false);
  let savingModel = $state(false);
  let modelsLoading = $state(false);
  let accounts = $state<Account[]>([]);
  let activeId = $state<string | null>(null);
  let model = $state("auto");
  let revision = $state(0);
  let pendingRevision = $state<number | null>(null);
  let models = $state<Model[]>([]);
  let notice = $state("");
  let error = $state("");
  let pendingUrl = $state("");
  let root = $state<HTMLDivElement>();

  let activeAccount = $derived(
    accounts.find((account) => account.id === activeId) ?? null,
  );
  let showAccounts = $derived(
    accounts.length > 1 || (accounts.length === 1 && !activeAccount),
  );
  let modelLabel = $derived(
    model === "auto"
      ? "Automatic"
      : (models.find((item) => item.slug === model)?.display_name ?? model),
  );
  let tooltip = $derived(
    activeAccount
      ? `${activeAccount.email || activeAccount.label} · ${modelLabel}`
      : "Connect an eligible ChatGPT Plus or Pro account",
  );

  function clearNotice() {
    notice = "";
    error = "";
    pendingUrl = "";
    pendingRevision = null;
  }

  function applyStatus(data: Status) {
    const nextRevision =
      typeof data.revision === "number" ? data.revision : revision;
    const completedPending =
      pendingRevision !== null && nextRevision !== pendingRevision;
    accounts = Array.isArray(data.accounts) ? data.accounts : [];
    activeId = typeof data.active === "string" ? data.active : null;
    model = typeof data.model === "string" && data.model ? data.model : "auto";
    revision = nextRevision;
    if (completedPending) {
      pendingUrl = "";
      pendingRevision = null;
      notice = "";
      error = "";
    }
    return completedPending;
  }

  async function postJson<T>(path: string, body: unknown = {}): Promise<T> {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(
        typeof data?.detail === "string"
          ? data.detail
          : "ChatGPT request failed. Please try again.",
      );
    }
    return data as T;
  }

  async function loadStatus() {
    try {
      const response = await fetch("/api/assessment/status");
      if (!response.ok) return;
      const data: Status = await response.json();
      const completed = applyStatus(data);
      if (completed && open && activeAccount?.planEnabled) {
        await loadModels();
      }
    } catch {
      // Keep offline study usable when status checks fail.
    }
  }

  async function loadModels() {
    if (!activeAccount || !activeAccount.planEnabled) {
      models = [];
      return;
    }
    modelsLoading = true;
    error = "";
    try {
      const response = await fetch("/api/auth/models");
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(
          typeof data?.detail === "string"
            ? data.detail
            : "Could not load available models.",
        );
      }
      models = Array.isArray(data.models) ? data.models : [];
    } catch (err) {
      models = [];
      error =
        err instanceof Error ? err.message : "Could not load available models.";
    } finally {
      modelsLoading = false;
    }
  }

  async function toggle() {
    open = !open;
    notice = "";
    error = "";
    if (open) {
      modelsLoading = true;
      try {
        await loadStatus();
        if (open && activeAccount?.planEnabled) await loadModels();
      } finally {
        modelsLoading = false;
      }
    }
  }

  async function connect(accountId?: string, promptConsent = false) {
    working = true;
    error = "";
    notice = "";
    pendingUrl = "";
    const baselineRevision = revision;
    try {
      const data = await postJson<{ url: string }>("/api/auth/start", {
        account: accountId ?? null,
        prompt_consent: promptConsent,
      });
      if (!data.url) {
        throw new Error("Missing OpenAI sign-in URL.");
      }
      pendingRevision = baselineRevision;
      pendingUrl = data.url;
      notice =
        "Finish signing in in the new tab. This page updates when you return.";
      window.open(data.url, "_blank", "noopener,noreferrer");
    } catch (err) {
      pendingRevision = null;
      error =
        err instanceof Error ? err.message : "Could not start ChatGPT sign-in.";
    } finally {
      working = false;
    }
  }

  async function selectAccount(accountId: string) {
    working = true;
    error = "";
    notice = "";
    try {
      const data = await postJson<Status>("/api/auth/account", {
        account: accountId,
      });
      applyStatus(data);
      models = [];
      if (activeAccount?.planEnabled) {
        await loadModels();
      }
    } catch (err) {
      error = err instanceof Error ? err.message : "Could not switch accounts.";
    } finally {
      working = false;
    }
  }

  async function selectModel(value: string) {
    if (working || modelsLoading) return;
    working = savingModel = true;
    const previous = model;
    model = value;
    error = "";
    try {
      const data = await postJson<Status>("/api/auth/model", { model: value });
      applyStatus(data);
    } catch (err) {
      model = previous;
      error = err instanceof Error ? err.message : "Could not save model.";
    } finally {
      working = savingModel = false;
    }
  }

  async function removeAccount(accountId: string) {
    working = true;
    error = "";
    notice = "";
    try {
      const data = await postJson<Status>("/api/auth/remove", {
        account: accountId,
      });
      applyStatus(data);
    } catch (err) {
      error = err instanceof Error ? err.message : "Could not remove account.";
    } finally {
      working = false;
    }
  }

  async function signOut(accountId?: string) {
    working = true;
    error = "";
    notice = "";
    pendingUrl = "";
    pendingRevision = null;
    try {
      const data = await postJson<Status & { revoked?: boolean }>(
        "/api/auth/signout",
        { account: accountId ?? activeId ?? null },
      );
      applyStatus(data);
      models = [];
      notice =
        data.revoked === false
          ? "Signed out locally. If needed, disconnect DSA Coach in ChatGPT settings."
          : "Signed out and requested token revocation.";
    } catch (err) {
      error = err instanceof Error ? err.message : "Could not sign out.";
    } finally {
      working = false;
    }
  }

  onMount(() => {
    loading = true;
    loadStatus().finally(() => {
      loading = false;
    });

    const onRefresh = () => {
      if (document.visibilityState === "visible") {
        loadStatus();
      }
    };
    const onPointerDown = (event: MouseEvent) => {
      if (open && root && !root.contains(event.target as Node)) {
        open = false;
      }
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (open && event.key === "Escape") {
        open = false;
      }
    };
    window.addEventListener("focus", onRefresh);
    document.addEventListener("visibilitychange", onRefresh);
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      window.removeEventListener("focus", onRefresh);
      document.removeEventListener("visibilitychange", onRefresh);
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  });
</script>

<div class="chatgpt" bind:this={root}>
  {#if activeAccount || accounts.length}
    <button
      class="profile"
      type="button"
      aria-haspopup="dialog"
      aria-expanded={open}
      aria-label={activeAccount
        ? `ChatGPT account ${activeAccount.email || activeAccount.label}`
        : "ChatGPT account settings"}
      title={tooltip}
      onclick={toggle}
    >
      <span class="label">ChatGPT</span>
      <span class={{ avatar: true, connected: Boolean(activeAccount) }}>
        <User size={18} strokeWidth={1.9} aria-hidden="true" />
      </span>
      <ChevronDown size={16} aria-hidden="true" />
    </button>
  {:else}
    <button
      class="connect"
      type="button"
      disabled={working || loading}
      onclick={() => connect()}
      title="Optional GPT feedback and interview practice require an eligible ChatGPT Plus or Pro account"
    >
      {#if working || loading}<span class="spinner" aria-hidden="true"
        ></span>{/if}
      <span>Continue with ChatGPT</span>
    </button>
  {/if}

  {#if open}
    <div class="panel" role="dialog" aria-label="ChatGPT settings">
      {#if activeAccount}
        <div class="summary">
          <strong>{activeAccount.email || activeAccount.label}</strong>
          <span class={{ warn: !activeAccount.planEnabled }}>
            {activeAccount.planEnabled
              ? "Connected · ChatGPT plan"
              : "Plan usage not enabled"}
          </span>
        </div>

        {#if !activeAccount.planEnabled}
          <button
            class="action primary-action"
            type="button"
            disabled={working}
            onclick={() => connect(activeAccount.id, true)}
          >
            <RefreshCw size={15} aria-hidden="true" />
            Enable plan usage
          </button>
        {:else}
          <ModelSelect
            {models}
            value={model}
            loading={modelsLoading}
            saving={savingModel}
            disabled={working || modelsLoading}
            onchange={selectModel}
          />
        {/if}
      {:else}
        <p class="empty">
          Local lessons and tests work offline. Connect an eligible ChatGPT Plus
          or Pro account for GPT feedback and interviews.
        </p>
      {/if}

      {#if showAccounts}
        <div class="section">
          <div class="section-title">Accounts</div>
          {#each accounts as account (account.id)}
            <div class="account-row">
              <button
                class="account-btn"
                type="button"
                disabled={working}
                onclick={() =>
                  account.connected
                    ? selectAccount(account.id)
                    : connect(account.id)}
              >
                <span class="account-name">
                  {account.email || account.label}
                </span>
                {#if account.id === activeId}
                  <Check size={15} aria-hidden="true" />
                {:else if !account.connected}
                  <span class="reconnect-tag">Reconnect</span>
                {/if}
              </button>
              {#if !account.connected}
                <button
                  class="remove-btn"
                  type="button"
                  disabled={working}
                  aria-label={`Remove ${account.email || account.label}`}
                  title="Remove saved account"
                  onclick={() => removeAccount(account.id)}
                >
                  <X size={14} aria-hidden="true" />
                </button>
              {/if}
            </div>
          {/each}
        </div>
      {/if}

      <div class="section actions">
        <button
          class="action"
          type="button"
          disabled={working}
          onclick={() => connect()}
        >
          {#if working && !savingModel}<span class="spinner" aria-hidden="true"
            ></span>{:else}<Plus size={15} aria-hidden="true" />{/if}
          {activeAccount ? "Connect another account" : "Continue with ChatGPT"}
        </button>

        {#if activeAccount}
          <button
            class="action"
            type="button"
            disabled={working}
            onclick={() => connect(activeAccount.id)}
          >
            <RefreshCw size={15} aria-hidden="true" />
            Reconnect
          </button>
          <a
            class="action"
            href="https://chatgpt.com/settings/usage"
            target="_blank"
            rel="noopener noreferrer"
          >
            <ExternalLink size={15} aria-hidden="true" />
            Check usage
          </a>
          <button
            class="action danger"
            type="button"
            disabled={working}
            onclick={() => signOut(activeAccount.id)}
          >
            <LogOut size={15} aria-hidden="true" />
            Sign out
          </button>
        {/if}
      </div>

      {#if notice || pendingUrl}
        <div class="notice-box" role="status">
          <div class="notice-head">
            {#if notice}<p class="note">{notice}</p>{/if}
            <button
              class="dismiss-btn"
              type="button"
              aria-label="Dismiss notice"
              onclick={clearNotice}
            >
              <X size={14} aria-hidden="true" />
            </button>
          </div>
          {#if pendingUrl}
            <a
              class="signin-link"
              href={pendingUrl}
              target="_blank"
              rel="noopener noreferrer"
            >
              Open sign-in page
              <ExternalLink size={13} aria-hidden="true" />
            </a>
          {/if}
        </div>
      {/if}
      {#if error}<p class="note error" role="alert">{error}</p>{/if}
    </div>
  {:else if pendingUrl || notice || error}
    <div class="panel toast" role="status">
      <div class="notice-head">
        {#if notice}<p class="note">{notice}</p>{/if}
        {#if error}<p class="note error" role="alert">{error}</p>{/if}
        <button
          class="dismiss-btn"
          type="button"
          aria-label="Dismiss notice"
          onclick={clearNotice}
        >
          <X size={14} aria-hidden="true" />
        </button>
      </div>
      {#if pendingUrl}
        <a
          class="signin-link"
          href={pendingUrl}
          target="_blank"
          rel="noopener noreferrer"
        >
          Open sign-in page
          <ExternalLink size={13} aria-hidden="true" />
        </a>
      {/if}
    </div>
  {/if}
</div>

<style>
  .chatgpt {
    position: relative;
    flex: none;
  }
  .profile {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    height: 44px;
    padding: 4px 10px 4px 14px;
    border-radius: 999px;
    border: 1px solid var(--edge);
    background: #eef4f0;
    color: var(--ink);
    font-size: 14px;
    font-weight: 600;
  }
  .profile:hover:not(:disabled) {
    background: #e3eee7;
  }
  .avatar {
    display: inline-grid;
    place-items: center;
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: #e4ebe6;
    color: var(--sub);
  }
  .avatar.connected {
    background: #d8ece2;
    color: #21644f;
  }
  .connect {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    height: 40px;
    padding: 0 16px;
    border-radius: 999px;
    border: 1px solid #21644f;
    background: #21644f;
    color: #fff;
    font-size: 14px;
    font-weight: 600;
    white-space: nowrap;
  }
  .connect:hover:not(:disabled) {
    background: #1a503f;
  }
  .panel {
    position: absolute;
    right: 0;
    top: calc(100% + 10px);
    z-index: 60;
    width: min(320px, calc(100vw - 24px));
    max-height: calc(100dvh - var(--bar) - 16px);
    overflow-y: auto;
    overscroll-behavior: contain;
    background: #fff;
    border: 1px solid var(--edge);
    border-radius: 16px;
    padding: 14px;
    box-shadow: 0 14px 36px rgba(17, 36, 26, 0.12);
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .toast {
    width: min(280px, calc(100vw - 24px));
  }
  .summary {
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding-bottom: 10px;
    border-bottom: 1px solid var(--edge);
  }
  .summary strong {
    font-size: 14px;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .summary span {
    font-size: 12px;
    color: #21644f;
  }
  .summary span.warn {
    color: #8b4d0c;
  }
  .empty {
    margin: 0;
    font-size: 13px;
    line-height: 1.45;
    color: var(--sub);
  }
  .section {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding-top: 8px;
    border-top: 1px solid var(--edge);
  }
  .section-title {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--sub);
    padding: 0 6px 2px;
  }
  .chatgpt :global(button:focus-visible),
  .chatgpt a:focus-visible {
    outline: 2px solid #509884;
    outline-offset: 2px;
  }
  .account-row {
    display: flex;
    align-items: center;
    gap: 2px;
  }
  .account-btn {
    flex: 1;
    min-width: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    border: 0;
    border-radius: 9px;
    padding: 7px 8px;
    font-size: 13px;
    color: var(--ink);
    background: transparent;
    text-align: left;
  }
  .account-btn:hover:not(:disabled) {
    background: #f3f7f4;
  }
  .account-name {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .reconnect-tag {
    color: #21644f;
    font-size: 12px;
    font-weight: 600;
    white-space: nowrap;
    flex: none;
  }
  .remove-btn,
  .dismiss-btn {
    display: inline-grid;
    place-items: center;
    flex: none;
    border: 0;
    border-radius: 7px;
    width: 26px;
    height: 26px;
    padding: 0;
    color: var(--sub);
    background: transparent;
  }
  .remove-btn:hover:not(:disabled),
  .dismiss-btn:hover:not(:disabled) {
    background: #eef4f0;
    color: var(--ink);
  }
  .notice-box {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 10px;
    border-radius: 10px;
    background: #f4f8f5;
    border: 1px solid var(--edge);
  }
  .notice-head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 8px;
  }
  .signin-link {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    padding: 7px 10px;
    border-radius: 8px;
    border: 1px solid var(--edge);
    background: #fff;
    color: #21644f;
    font-size: 13px;
    font-weight: 600;
    text-decoration: none;
  }
  .signin-link:hover {
    background: #eef4f0;
    border-color: #c6d7cd;
  }
  .action {
    width: 100%;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    border: 0;
    border-radius: 9px;
    padding: 8px 10px;
    font-size: 14px;
    font-weight: 500;
    color: var(--ink);
    background: transparent;
    text-decoration: none;
    text-align: left;
    box-sizing: border-box;
  }
  .action:hover:not(:disabled) {
    background: #f3f7f4;
  }
  .primary-action {
    justify-content: center;
    background: #21644f;
    color: #fff;
  }
  .primary-action:hover:not(:disabled) {
    background: #1a503f;
  }
  .danger {
    color: #8b2d2d;
  }
  .note {
    margin: 0;
    font-size: 12px;
    line-height: 1.4;
    color: var(--sub);
  }
  .note.error {
    color: #8b2d2d;
  }
  @media (max-width: 660px) {
    .label {
      display: none;
    }
    .profile {
      padding: 4px 8px 4px 4px;
      gap: 4px;
    }
    .connect {
      padding: 0 12px;
      font-size: 13px;
    }
  }
</style>
