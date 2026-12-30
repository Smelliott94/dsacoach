import type { Problem } from "./model";

declare global {
  interface Window {
    runtimeConfig?: { runnerOrigin: string };
  }
}

export const runnerOrigin =
  window.runtimeConfig?.runnerOrigin ?? "http://127.0.0.1:8766";

export type TestReport = {
  code: string;
  system?: boolean;
  rows?: { input: string; want: string; got: string; ok: boolean }[];
  error?: string;
  output?: string;
};

export function testVerdict(report?: TestReport) {
  if (!report || report.system) return undefined;
  if (report.error) return false;
  return report.rows?.length ? report.rows.every((row) => row.ok) : undefined;
}

export function runPython(
  frame: HTMLIFrameElement,
  code: string,
  tests: Problem["tests"],
): Promise<TestReport> {
  return new Promise((resolve) => {
    const target = frame.contentWindow;
    function finish(data: Omit<TestReport, "code">) {
      clearTimeout(timer);
      frame.removeEventListener("load", submit);
      window.removeEventListener("message", receive);
      resolve({ ...data, code });
    }
    function receive(event: MessageEvent) {
      if (event.source === target && event.origin === runnerOrigin)
        finish(event.data);
    }
    const timer = setTimeout(
      () =>
        finish({
          system: true,
          error: `Runner unavailable. Check ${runnerOrigin}.`,
        }),
      36000,
    );
    window.addEventListener("message", receive);
    function submit() {
      try {
        if (!target) throw new Error("Python runner is not ready.");
        target.postMessage({ code, tests }, runnerOrigin);
      } catch (error) {
        finish({ system: true, error: String(error) });
      }
    }
    if (frame.hasAttribute("data-loading"))
      frame.addEventListener("load", submit, { once: true });
    else submit();
  });
}
