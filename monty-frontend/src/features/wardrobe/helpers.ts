import { CATEGORIES, CATEGORY_LABELS } from './labels';
import type { ItemCategory, ItemDraft, TagSuggestion, WardrobeItem } from './types';

export type CategoryFilter = ItemCategory | 'all';

/** Mirrors the backend limit (`MAX_OUTFIT_ITEMS`). */
export const MAX_OUTFIT_ITEMS = 12;

export function itemTitle(item: Pick<WardrobeItem, 'name' | 'category'>): string {
  return item.name ?? CATEGORY_LABELS[item.category];
}

export function filterByCategory<T extends Pick<WardrobeItem, 'category'>>(items: T[], filter: CategoryFilter): T[] {
  return filter === 'all' ? items : items.filter(i => i.category === filter);
}

/** Categories that have at least one item, in the canonical order, with counts. */
export function categoryCounts(items: Pick<WardrobeItem, 'category'>[]): { category: ItemCategory; count: number }[] {
  const counts = new Map<ItemCategory, number>();
  for (const item of items) counts.set(item.category, (counts.get(item.category) ?? 0) + 1);
  return CATEGORIES.filter(c => counts.has(c)).map(c => ({ category: c, count: counts.get(c) ?? 0 }));
}

/**
 * What the edit form shows: the user's edits win, then the AI suggestion fills only fields the
 * item does not have yet, then the saved value. The suggestion never overwrites saved data.
 */
export function mergeDraft(item: WardrobeItem, suggestion: TagSuggestion | undefined, edits: Partial<ItemDraft>): ItemDraft {
  const s = suggestion;
  return {
    name: 'name' in edits ? edits.name ?? null : item.name ?? s?.name ?? null,
    category: edits.category ?? (item.category === 'other' && s?.category ? s.category : item.category),
    color: 'color' in edits ? edits.color ?? null : item.color ?? s?.color ?? null,
    seasons: edits.seasons ?? (item.seasons.length > 0 ? item.seasons : s?.seasons ?? []),
    brand: 'brand' in edits ? edits.brand ?? null : item.brand,
  };
}

/** Items still waiting for background removal — the list refreshes until they are done. */
export function hasPendingCutouts(items: Pick<WardrobeItem, 'cutout'>[] | undefined): boolean {
  return (items ?? []).some(i => i.cutout === 'pending');
}

export function toggleId(ids: number[], id: number): number[] {
  return ids.includes(id) ? ids.filter(x => x !== id) : [...ids, id];
}

export function blankToNull(value: string): string | null {
  const trimmed = value.trim();
  return trimmed === '' ? null : trimmed;
}
