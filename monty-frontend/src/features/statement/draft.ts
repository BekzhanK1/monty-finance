import type { Choice, Draft } from './review';

const KEY = 'monty-statement-draft';

// The sheet opens by itself once per file and app launch; closing it leaves the banner on home.
const opened = new Set<string>();
export const markOpened = (fileId: string) => { opened.add(fileId); };
export const openedFiles = (): ReadonlySet<string> => new Set(opened);

/** Choices made for a shared file, so a review closed half-way continues from the same card. */
export function loadDraft(fileId: string): Draft {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? 'null') as { fileId: string; decisions: Draft } | null;
    return saved?.fileId === fileId ? saved.decisions : {};
  } catch {
    return {};
  }
}

/** Only the latest file is kept. */
export function saveDraft(fileId: string, keys: string[], decision: { choice?: Choice; comment?: string }): void {
  const decisions = loadDraft(fileId);
  for (const key of keys) decisions[key] = { ...decisions[key], ...decision };
  try {
    localStorage.setItem(KEY, JSON.stringify({ fileId, decisions }));
  } catch {
    // No storage (private mode): the review still works, it just starts over next time.
  }
}

export function clearDraft(): void {
  try {
    localStorage.removeItem(KEY);
  } catch {
    // Same as above.
  }
}
