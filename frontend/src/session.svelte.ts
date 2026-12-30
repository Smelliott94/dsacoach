import { onMount } from "svelte";
import { ProgressStore } from "./session/progress.svelte";
import { Navigation } from "./session/navigation.svelte";
import { PracticeSession } from "./session/practice.svelte";
import { CodeRunner } from "./session/runner.svelte";
import { BackupManager } from "./session/backup.svelte";

export class StudySession {
  now = $state(Date.now());
  notice = $state("");
  busy = $state(false);

  readonly progress = new ProgressStore(this);
  readonly navigation = new Navigation(this, this.progress);
  readonly practice = new PracticeSession(this, this.progress, this.navigation);
  readonly runner = new CodeRunner(this, this.practice);
  readonly backup = new BackupManager(this, this.progress, () => {
    this.navigation.clearTabs();
    this.runner.historyCode = {};
  });
  mount() {
    onMount(() => {
      this.progress
        .load()
        .then(() => {
          this.navigation.id = this.progress.course[0].id;
        })
        .catch((e) => (this.notice = String(e)));
      const t = setInterval(() => (this.now = Date.now()), 1000);
      return () => clearInterval(t);
    });
    $effect(() => this.practice.autosave());
  }
}
