<script lang="ts">
  import { onMount } from "svelte";
  import { EditorView, basicSetup } from "codemirror";
  import { python } from "@codemirror/lang-python";
  import { keymap } from "@codemirror/view";
  import { indentWithTab } from "@codemirror/commands";
  import { indentUnit } from "@codemirror/language";
  import { Prec } from "@codemirror/state";
  import {
    autocompletion,
    moveCompletionSelection,
    startCompletion,
  } from "@codemirror/autocomplete";
  let { value = $bindable("") } = $props();
  let host: HTMLDivElement;
  let view: EditorView;
  $effect(() => {
    const doc = value;
    if (view && view.state.doc.toString() !== doc)
      view.dispatch({
        changes: { from: 0, to: view.state.doc.length, insert: doc },
      });
  });
  onMount(() => {
    view = new EditorView({
      parent: host,
      doc: value,
      extensions: [
        autocompletion({ interactionDelay: 0 }),
        Prec.highest(
          keymap.of([
            { key: "Mod-Space", run: startCompletion },
            {
              key: "Tab",
              run: moveCompletionSelection(true),
              shift: moveCompletionSelection(false),
            },
          ]),
        ),
        // Let completion and snippet keymaps handle Tab and Escape first.
        keymap.of([
          indentWithTab,
          {
            key: "Escape",
            run(editor) {
              editor.contentDOM.blur();
              return true;
            },
          },
        ]),
        indentUnit.of("    "),
        basicSetup,
        python(),
        EditorView.lineWrapping,
        EditorView.updateListener.of((u) => {
          if (u.docChanged) value = u.state.doc.toString();
        }),
      ],
    });
    return () => view.destroy();
  });
</script>

<div bind:this={host}></div>
