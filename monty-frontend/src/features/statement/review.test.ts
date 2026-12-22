import { describe, expect, it } from 'vitest';
import type { StatementItem } from '../../types';
import { choose, sections, toImport, toRows } from './review';

const item = (patch: Partial<StatementItem>): StatementItem => ({
  op_date: '2026-12-24', amount: -500000, kind: 'Перевод', details: 'Асем Т.', ordinal: 1,
  category_id: null, skipped: false, note: null, ...patch,
});

describe('statement review', () => {
  it('spreads a first decision to the undecided rows of the same person and direction only', () => {
    const rows = toRows([
      item({}), item({ ordinal: 2 }), item({ ordinal: 3, category_id: 7 }),
      item({ amount: 500000, kind: 'Пополнение' }), item({ details: 'Дана К.' }),
    ]);
    const next = choose(rows, rows[0].key, 'skip');
    expect(next.map(r => r.choice)).toEqual(['skip', 'skip', 7, null, null]);
    // Changing an already decided row touches that row alone.
    expect(choose(next, next[1].key, 5).map(r => r.choice)).toEqual(['skip', 5, 7, null, null]);
  });

  it('keeps a row in its section after a decision', () => {
    const initial = toRows([item({}), item({ ordinal: 2, category_id: 7 }), item({ ordinal: 3, skipped: true })]);
    const groups = sections(choose(initial, initial[0].key, 5), initial);
    expect([groups.undecided, groups.suggested, groups.skipped].map(g => g.length)).toEqual([1, 1, 1]);
  });

  it('sends skipped rows with no category so the server remembers them', () => {
    const rows = toRows([item({ skipped: true, category_id: 7 }), item({ ordinal: 2, category_id: 7 })]);
    const statement = { bank: 'kaspi' as const, account: '1234', since: '', covered_until: '', already_imported: 0, items: [] };
    expect(toImport(statement, rows).items.map(i => i.category_id)).toEqual([null, 7]);
    expect(toImport(statement, rows).items[0]).not.toHaveProperty('note');
  });
});
