// @vitest-environment jsdom
import { render, fireEvent, screen } from "@testing-library/svelte";
import { it, expect, vi } from "vitest";
import App from "./App.svelte";
import course from "../../curriculum/course.json";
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
