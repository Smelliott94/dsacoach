// @vitest-environment jsdom
import { render, fireEvent, screen, cleanup } from "@testing-library/svelte";
import { afterEach, it, expect, vi } from "vitest";
import StorageStatus from "./StorageStatus.svelte";
import ChatGPT from "./ChatGPT.svelte";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("probes storage status on hover without fetching on mount", async () => {
  const fetchMock = vi.fn(async () => ({
    ok: true,
    json: async () => ({
      engine: "Turso",
      database: "dsacoach-db",
      host: "dsacoach-db.turso.io",
      connected: true,
      latencyMs: 42,
      events: 12,
      study: 3,
      known: 1,
    }),
  }));
  vi.stubGlobal("fetch", fetchMock);
  render(StorageStatus, { remote: true });
  const trigger = screen.getByRole("button", { name: "Saved to Turso" });
  expect(fetchMock).not.toHaveBeenCalled();

  await fireEvent.mouseEnter(trigger);
  await screen.findByText("Connected");
  expect(fetchMock).toHaveBeenCalledWith(
    "/api/storage/status",
    expect.objectContaining({
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{}",
    }),
  );
  screen.getByText("42 ms");
  screen.getByText("dsacoach-db.turso.io");
  screen.getByText("12");
});

it("shows unavailable state when storage probe fails", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => ({
      ok: true,
      json: async () => ({
        engine: "Turso",
        database: "dsacoach-db",
        host: "dsacoach-db.turso.io",
        connected: false,
      }),
    })),
  );
  render(StorageStatus, { remote: true });
  await fireEvent.click(screen.getByRole("button", { name: "Saved to Turso" }));
  await screen.findByText("Unavailable");
});

it("shows ChatGPT menu, loads models, updates selection, and signs out", async () => {
  let status = {
    active: "acct_1",
    model: "auto",
    accounts: [
      {
        id: "acct_1",
        label: "learner@example.com",
        email: "learner@example.com",
        connected: true,
        planEnabled: true,
      },
    ],
  };
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    if (url === "/api/assessment/status") {
      return { ok: true, json: async () => status };
    }
    if (url === "/api/auth/models") {
      return {
        ok: true,
        json: async () => ({
          models: [{ slug: "gpt-test", display_name: "GPT Test" }],
        }),
      };
    }
    if (url === "/api/auth/model") {
      const body = JSON.parse(String(init?.body));
      status = { ...status, model: body.model };
      return { ok: true, json: async () => status };
    }
    if (url === "/api/auth/signout") {
      status = {
        active: null as unknown as string,
        model: "auto",
        accounts: [
          { ...status.accounts[0], connected: false, planEnabled: false },
        ],
      };
      return { ok: true, json: async () => ({ ...status, revoked: true }) };
    }
    throw new Error(`Unexpected fetch: ${url}`);
  });
  vi.stubGlobal("fetch", fetchMock);
  render(ChatGPT);

  const profile = await screen.findByRole("button", {
    name: /ChatGPT account learner@example.com/,
  });
  await fireEvent.click(profile);
  const select = await screen.findByRole("combobox", { name: "ChatGPT model" });
  await vi.waitFor(() =>
    expect(select.getAttribute("aria-disabled")).toBe("false"),
  );
  expect(select.tagName).toBe("BUTTON");
  await fireEvent.keyDown(select, { key: "ArrowDown" });
  await fireEvent.keyDown(select, { key: "End" });
  expect(select.getAttribute("aria-activedescendant")).toBe(
    screen.getByRole("option", { name: "GPT Test" }).id,
  );
  await fireEvent.keyDown(select, { key: "Escape" });
  expect(screen.queryByRole("listbox")).toBeNull();
  expect(status.model).toBe("auto");
  await fireEvent.click(select);
  await fireEvent.click(
    await screen.findByRole("option", { name: "GPT Test" }),
  );
  expect(screen.queryByRole("listbox")).toBeNull();
  expect(status.model).toBe("gpt-test");

  await fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
  await screen.findByText(/Signed out and requested token revocation/);
});

it("manages disconnected accounts and auto-clears waiting sign-in notice", async () => {
  let status = {
    active: "acct_2",
    model: "auto",
    revision: 1,
    accounts: [
      {
        id: "acct_1",
        label: "learner@example.com · 1",
        email: null,
        connected: false,
        planEnabled: false,
      },
      {
        id: "acct_2",
        label: "learner@example.com",
        email: "learner@example.com",
        connected: true,
        planEnabled: true,
      },
    ],
  };
  const openSpy = vi.fn(() => null);
  vi.stubGlobal("open", openSpy);
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    if (url === "/api/assessment/status") {
      return { ok: true, json: async () => status };
    }
    if (url === "/api/auth/models") {
      return { ok: true, json: async () => ({ models: [] }) };
    }
    if (url === "/api/auth/start") {
      return {
        ok: true,
        json: async () => ({ url: "https://auth.openai.com/authorize?x=1" }),
      };
    }
    if (url === "/api/auth/remove") {
      const body = JSON.parse(String(init?.body));
      status = {
        ...status,
        accounts: status.accounts.filter((a) => a.id !== body.account),
      };
      return { ok: true, json: async () => ({ ...status, revoked: false }) };
    }
    throw new Error(`Unexpected fetch: ${url}`);
  });
  vi.stubGlobal("fetch", fetchMock);
  render(ChatGPT);

  await fireEvent.click(
    await screen.findByRole("button", {
      name: /ChatGPT account learner@example.com/,
    }),
  );
  // Disconnected entry shows Remove button; clicking removes it and hides redundant Accounts list.
  await fireEvent.click(
    await screen.findByRole("button", {
      name: "Remove learner@example.com · 1",
    }),
  );
  await vi.waitFor(() => {
    expect(screen.queryByText("Accounts")).toBeNull();
  });

  // Starting sign-in shows clean waiting text (never claims tab was blocked).
  await fireEvent.click(screen.getByRole("button", { name: "Reconnect" }));
  await screen.findByText(/Finish signing in in the new tab/);
  expect(screen.queryByText(/blocked the tab/i)).toBeNull();
  const link = screen.getByRole("link", { name: /Open sign-in page/ });
  expect(link.getAttribute("href")).toBe(
    "https://auth.openai.com/authorize?x=1",
  );

  // Returning after auth completes (revision increments) clears the notice.
  status = { ...status, revision: 2 };
  await fireEvent.focus(window);
  await vi.waitFor(() => {
    expect(screen.queryByText(/Finish signing in in the new tab/)).toBeNull();
  });
});
