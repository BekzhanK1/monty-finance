import { describe, expect, it } from 'vitest';
import { categoryCounts, filterByCategory, hasPendingCutouts, itemTitle, mergeDraft, toggleId } from './helpers';
import type { TagSuggestion, WardrobeItem } from './types';

const blank: WardrobeItem = {
  id: 1, name: null, category: 'other', color: null, seasons: [], brand: null, photo_version: 'a1', cutout: 'done',
  created_at: '2026-11-29T10:00:00', updated_at: '2026-11-29T10:00:00',
};
const guess: TagSuggestion = { name: 'Белая рубашка', category: 'top', color: 'white', seasons: ['summer'] };

describe('mergeDraft', () => {
  it('fills an empty item from the suggestion', () => {
    expect(mergeDraft(blank, guess, {})).toEqual({
      name: 'Белая рубашка', category: 'top', color: 'white', seasons: ['summer'], brand: null,
    });
  });

  it('never overwrites saved values with the suggestion', () => {
    const saved = { ...blank, name: 'Моя рубашка', category: 'outerwear' as const, color: 'black' as const, seasons: ['winter' as const] };
    expect(mergeDraft(saved, guess, {})).toMatchObject({ name: 'Моя рубашка', category: 'outerwear', color: 'black', seasons: ['winter'] });
  });

  it('lets the user clear a suggested field', () => {
    expect(mergeDraft(blank, guess, { name: null, color: null })).toMatchObject({ name: null, color: null });
  });

  it('works before the suggestion arrives', () => {
    expect(mergeDraft(blank, undefined, { category: 'shoes' })).toMatchObject({ name: null, category: 'shoes', seasons: [] });
  });
});

describe('categories', () => {
  const items = [{ category: 'shoes' as const }, { category: 'top' as const }, { category: 'shoes' as const }];

  it('counts only present categories in canonical order', () => {
    expect(categoryCounts(items)).toEqual([{ category: 'top', count: 1 }, { category: 'shoes', count: 2 }]);
  });

  it('filters by category or returns everything', () => {
    expect(filterByCategory(items, 'shoes')).toHaveLength(2);
    expect(filterByCategory(items, 'all')).toHaveLength(3);
  });
});

it('itemTitle falls back to the category name', () => {
  expect(itemTitle(blank)).toBe('Другое');
  expect(itemTitle({ ...blank, name: 'Кеды' })).toBe('Кеды');
});

it('toggleId adds to the end and removes', () => {
  expect(toggleId([3, 1], 2)).toEqual([3, 1, 2]);
  expect(toggleId([3, 1, 2], 1)).toEqual([3, 2]);
});

it('hasPendingCutouts keeps polling only while something is queued', () => {
  expect(hasPendingCutouts([{ cutout: 'done' }, { cutout: 'pending' }])).toBe(true);
  expect(hasPendingCutouts([{ cutout: 'done' }, { cutout: 'off' }, { cutout: 'failed' }])).toBe(false);
  expect(hasPendingCutouts(undefined)).toBe(false);
});
