/**
 * Keeps the current draft in this browser only (localStorage), so a reload
 * or a failed request never loses the user's pasted text. Nothing is sent
 * anywhere. "Start fresh" clears it.
 */
import type { ProjectType } from "./contract";
import type { Workspace } from "./workspace";

const KEY = "briefready:draft:v1";

export interface Draft {
  text: string;
  projectType: ProjectType;
  workspace: Workspace | null;
  savedAt: string;
}

export function loadDraft(): Draft | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(KEY);
    if (!raw) return null;
    const draft = JSON.parse(raw) as Draft;
    return typeof draft.text === "string" ? draft : null;
  } catch {
    return null;
  }
}

export function saveDraft(draft: Omit<Draft, "savedAt">): void {
  try {
    window.localStorage.setItem(KEY, JSON.stringify({ ...draft, savedAt: new Date().toISOString() }));
  } catch {
    // Storage full or blocked (private mode): the app still works, it just won't restore.
  }
}

export function clearDraft(): void {
  try {
    window.localStorage.removeItem(KEY);
  } catch {
    // Nothing to clear.
  }
}
