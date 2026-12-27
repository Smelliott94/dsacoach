import { fireEvent, screen } from "@testing-library/svelte";

export async function click(name: RegExp) {
  await fireEvent.click(await screen.findByRole("button", { name }));
}
