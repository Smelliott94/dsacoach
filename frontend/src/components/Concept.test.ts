import { expect, it } from "vitest";
import course from "../../test-course.mjs";
import { mascotFile, mascots } from "./Concept.svelte";
import { readFileSync } from "node:fs";

it("matches each concept to a distinct offline animal with the same initial", () => {
  const files = new Set<string>();
  for (const { id, title } of course) {
    const concept = title.replace(/^In-place /, "");
    const animal = mascots[id];
    expect(animal?.[0], title).toBe(concept[0].toUpperCase());
    const file = mascotFile(animal);
    expect(files.has(file), title).toBe(false);
    files.add(file);
    expect(
      readFileSync("public/concepts/" + file).toString("ascii", 1, 4),
    ).toBe("PNG");
  }
});
