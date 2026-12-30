import { api } from "../lib/api";
import type { ProgressStore } from "./progress.svelte";
import type { SessionState } from "./state";

export class BackupManager {
  constructor(
    private readonly shared: SessionState,
    private readonly progress: ProgressStore,
    private readonly onRestore: () => void,
  ) {}
  backupTask = $state("");
  download = async () => {
    let backup = {
      version: 2,
      events: this.progress.events,
      known: this.progress.known,
      study: this.progress.records,
    };
    if (this.progress.remote) {
      this.backupTask = "Exporting…";
      try {
        const latest = await api.history();
        backup = {
          version: 2,
          study: latest.study ?? [],
          events: latest.events,
          known: latest.known ?? [],
        };
      } catch (e) {
        this.shared.notice = String(e);
        return;
      } finally {
        this.backupTask = "";
      }
    }
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(backup)], {
        type: "application/json",
      }),
    );
    a.download = "dsa-coach.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  restore = async (file?: File) => {
    const prompt = this.progress.remote
      ? "Replace all shared history in Turso with this backup? This affects every connected device."
      : "Replace all local history with this backup?";
    if (!file || !confirm(prompt)) return;
    this.backupTask = "Restoring…";
    try {
      await api.restore(JSON.parse(await file.text()));
      this.progress.applyHistory(await api.history());
      this.onRestore();
      this.shared.notice = "Backup restored.";
    } catch (e) {
      this.shared.notice = String(e);
    } finally {
      this.backupTask = "";
    }
  };
}
