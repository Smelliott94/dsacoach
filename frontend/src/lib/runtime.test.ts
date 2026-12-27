// @vitest-environment jsdom
import { expect, it, vi } from "vitest";
import { runnerOrigin, runPython, testVerdict } from "./runtime";

it("only accepts results from the designated runtime window and origin", async () => {
  const frame = document.createElement("iframe");
  document.body.append(frame);
  const target = frame.contentWindow!;
  const send = vi.spyOn(target, "postMessage").mockImplementation(() => {});
  const result = runPython(frame, "pass", []);
  expect(send).toHaveBeenCalledWith({ code: "pass", tests: [] }, runnerOrigin);
  const respond = (source: Window, origin: string, error: string) =>
    window.dispatchEvent(
      new MessageEvent("message", { source, origin, data: { error } }),
    );
  respond(window, runnerOrigin, "wrong frame");
  respond(target, "http://localhost:8766", "wrong origin");
  respond(target, runnerOrigin, "actual error");
  expect(await result).toEqual({ code: "pass", error: "actual error" });
  frame.remove();
});

it("keeps runtime outages out of the review schedule", () => {
  expect(
    testVerdict({ code: "", system: true, error: "startup" }),
  ).toBeUndefined();
  expect(testVerdict({ code: "", error: "syntax" })).toBe(false);
});
