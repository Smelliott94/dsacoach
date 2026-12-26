// @vitest-environment jsdom
import { render, screen, fireEvent } from "@testing-library/svelte";
import { it, expect, vi } from "vitest";
import ReviewCalendar from "./ReviewCalendar.svelte";
import course from "../../curriculum/course.json";

it("groups local dates across months, keeps overdue tasks accessible and opens the correct exercise", async () => {
  const open = vi.fn();
  const now = new Date(2028, 1, 29, 12).getTime();
  render(ReviewCalendar, {
    course,
    now,
    open,
    reviews: [
      { unit: 0, step: 2, due: new Date(2028, 0, 31).getTime() },
      { unit: 1, step: 3, due: new Date(2028, 2, 1, 0, 1).getTime() },
      { unit: 2, step: 4, due: new Date(2028, 2, 1, 23, 59).getTime() },
    ],
  });
  const click = (name: RegExp) =>
    fireEvent.click(screen.getByRole("button", { name }));
  expect(document.querySelectorAll(".grid button")).toHaveLength(29);
  screen.getByText("Linear scan");
  await click(/Next month/);
  await click(/, 2 reviews$/);
  screen.getByText("Mystery pattern");
  expect(screen.queryByText(course[1].title)).toBeNull();
  await click(/Mystery pattern/);
  expect(open).toHaveBeenCalledWith(1, 3);
  await click(/Today/);
  screen.getByText(/No reviews scheduled/);
  await click(/Due now/);
  await click(/Linear scan/);
  expect(open).toHaveBeenCalledWith(0, 2);
});
