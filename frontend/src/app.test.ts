// @vitest-environment jsdom
import { render, fireEvent, screen, cleanup } from "@testing-library/svelte";
import { afterEach, it, expect, vi } from "vitest";
import App from "./App.svelte";
import course from "../../curriculum/course.json";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
it("opens a lesson, records recall, then masks the challenge topic", async () => {
  vi.stubGlobal("scrollTo", () => {});
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url) => ({
      ok: true,
      json: async () => (url === "/api/course" ? course : { events: [] }),
    })),
  );
  render(App);
  async function click(name: RegExp) {
    await fireEvent.click(await screen.findByRole("button", { name }));
  }
  await click(/Start session/);
  expect(document.querySelector(".trace-call")?.textContent).toContain(
    course[0].base.calls[0],
  );
  await click(/Step →/);
  await click(/Test my recall/);
  await fireEvent.input(screen.getByRole("textbox"), {
    target: { value: "Maintain the prefix maximum in linear time." },
  });
  await click(/Check myself/);
  await click(/Yes, all three/);
  await screen.findByText("Passed independently");
  await click(/Continue/);
  await fireEvent.input(screen.getByRole("textbox"), {
    target: { value: "7" },
  });
  await click(/Check answer/);
  await screen.findByText("Passed independently");
  await click(/Continue/);
  expect(document.querySelector(".cm-content")).toBeTruthy();
  await click(/Challenge/);
  expect(document.querySelector("small")?.textContent).toMatch(
    /MIXED PATTERNS/,
  );
  await click(/Progress/);
  await screen.findByText(/Understanding · 2/);
});

it("can pause the last concept and resume from Roadmap after reload", async () => {
  vi.stubGlobal("scrollTo", () => {});
  let known: number[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url, init) => {
      if (url === "/api/known") {
        const change = JSON.parse(init.body);
        known = change.known ? [change.unit] : [];
      }
      return {
        ok: true,
        json: async () =>
          url === "/api/course" ? course.slice(0, 1) : { events: [], known },
      };
    }),
  );
  const app = render(App);
  const click = async (name: RegExp) =>
    fireEvent.click(await screen.findByRole("button", { name }));
  await click(/Mark as known/);
  await screen.findByText("All concepts marked as known");
  expect(known).toEqual([0]);
  app.unmount();
  render(App);
  await screen.findByText("All concepts marked as known");
  await click(/View roadmap/);
  await click(/Linear scan · Known/);
  await click(/Resume reviews/);
  await screen.findByText(/added back to practice/);
  await click(/^Today$/);
  await screen.findByRole("heading", { name: "Linear scan" });
  expect(known).toEqual([]);
});
