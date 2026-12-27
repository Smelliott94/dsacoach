import { navigation } from "./navigation";
const mac = /Mac|iPhone|iPad/.test(navigator.platform);
export const mod = mac ? "⌘" : "Ctrl";

export const commands = {
  submit: mod + " Enter",
  assess: mod + " Shift Enter",
  format: mod + " Shift F",
  hint: mod + " Shift H",
};

export function keyboard(openHelp: () => void) {
  let prefixUntil = 0;
  function reset() {
    prefixUntil = 0;
  }

  function keydown(e: KeyboardEvent) {
    const target = e.target instanceof HTMLElement ? e.target : document.body;
    if (
      e.defaultPrevented ||
      e.isComposing ||
      target.closest('[role="combobox"], [role="listbox"]') ||
      document.querySelector("dialog[open]")
    )
      return;
    const key = e.key.toLowerCase();
    const prefixed = performance.now() < prefixUntil;
    if (!e.repeat) reset();
    if (e.altKey || (mac ? e.ctrlKey : e.metaKey)) return;

    function consume() {
      e.preventDefault();
      e.stopPropagation();
    }
    function activate(action: string) {
      const button = document.querySelector<HTMLButtonElement>(
        'button[data-key="' + action + '"]',
      );
      if (!button || button.closest("details:not([open])")) return;
      consume();
      if (!e.repeat && !button.disabled) button.click();
    }

    // Capture before CodeMirror handles Mod-Enter as insertBlankLine.
    if (mac ? e.metaKey : e.ctrlKey) {
      if (key === "enter") {
        consume();
        activate(
          e.shiftKey
            ? "assess"
            : target.matches("[data-journal]")
              ? "save"
              : "submit",
        );
      } else if (e.shiftKey && key === "f") activate("format");
      else if (e.shiftKey && key === "h") activate("hint");
      return;
    }
    if (
      target.closest(
        "textarea, input:not([type=checkbox]), select, [contenteditable], .cm-editor",
      )
    ) {
      if (key === "escape" && !target.closest(".cm-editor")) {
        consume();
        target.blur();
      }
      return;
    }
    if (key === "?") {
      consume();
      if (!e.repeat) openHelp();
      return;
    }
    if (e.shiftKey) return;
    if (prefixed && navigation.some((item) => item.key === key))
      return activate("go-" + key);
    if (key === "g") {
      if (!e.repeat) prefixUntil = performance.now() + 1200;
      return;
    }
    if (key === "enter" && target === document.body) return activate("resume");
    if (key === "/") {
      const search = document.querySelector<HTMLInputElement>("[data-search]");
      if (search) {
        consume();
        search.focus();
      }
      return;
    }
    if (key === " " && target.closest("button, summary, a, input")) return;
    if (/^[1-4]$/.test(key)) return activate("choice-" + key);
    const actions: Record<string, string> = {
      "[": "previous",
      "]": "next",
      " ": "play",
      arrowleft: "back",
      arrowright: "step",
      r: "reset",
    };
    if (Object.hasOwn(actions, key)) activate(actions[key]);
  }

  window.addEventListener("keydown", keydown, true);
  window.addEventListener("blur", reset);
  window.addEventListener("focusin", reset);
  return () => {
    window.removeEventListener("keydown", keydown, true);
    window.removeEventListener("blur", reset);
    window.removeEventListener("focusin", reset);
  };
}
