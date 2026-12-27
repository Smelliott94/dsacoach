import type { Attempt, Unit } from "./model";

export async function request<T>(
  path: string,
  method = "GET",
  data?: unknown,
): Promise<T> {
  const response = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!response.ok && response.status !== 422) {
    const error = await response.json();
    throw new Error(error.detail);
  }
  if (!response.ok)
    throw new Error(
      "Could not load or save this data. Check the server and backup format.",
    );
  return response.json();
}

export const api = {
  course: () => request<Unit[]>("course"),
  history: () =>
    request<{
      version: 1 | 2;
      study?: import("./study").RecordData[];
      events: Attempt[];
      known?: number[];
      storage?: "turso";
    }>("history"),
  setKnown: (unit: number, known: boolean) =>
    request<boolean>("known", "PUT", { unit, known }),
  record: (event: Attempt) => request<boolean>("history", "POST", event),
  restore: (backup: unknown) => request<boolean>("history", "PUT", backup),
  format: (code: string) =>
    request<{ code: string | null }>("format", "POST", { code }),
};
