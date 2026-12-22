import { describe, expect, it } from 'vitest';
import type { StatementItem } from '../../types';
import { cardsToReview, decide, sections, splitCard, toImport, toRows } from './review';

const item = (patch: Partial<StatementItem>): StatementItem => ({
  op_date: '2026-12-24', amount: -500000, kind: 'Перевод', details: 'Асем Т.', ordinal: 1,
  category_id: null, skipped: false, note: null, review: true, comment: null, duplicate_of: null, ...patch,
});

describe('statement review', () => {
  it('makes one card per counterparty and direction, and only for what needs a person', () => {
    const cards = cardsToReview(toRows([
      item({}), item({ ordinal: 2 }), item({ details: 'Дана К.' }),
      item({ amount: 500000 }),
      item({ ordinal: 3, skipped: true, note: 'Похоже, уже записано вручную', duplicate_of: 't1' }),
      item({ details: 'SHOP', category_id: 7, review: false }),
      item({ kind: 'Пополнение', details: 'Пополнение.', amount: 100 }),
      item({ kind: 'Пополнение', details: 'Пополнение.', amount: 200 }),
    ]));
    expect(cards.map(c => c.rows.length)).toEqual([2, 1, 1, 1, 1, 1]);
    expect(splitCard(cards[0]).map(c => c.rows.length)).toEqual([1, 1]);
  });

  it('keeps a row in its section after a decision', () => {
    const rows = toRows([item({}), item({ ordinal: 2, category_id: 7, review: false }), item({ ordinal: 3, skipped: true, review: false })]);
    const groups = sections(decide(rows, [rows[0].key], { choice: 'skip' }));
    expect([groups.reviewed, groups.known, groups.skipped].map(g => g.length)).toEqual([1, 1, 1]);
  });

  it('sends the name, and links a duplicate only when it is not counted', () => {
    const rows = decide(toRows([item({ skipped: true, duplicate_of: 't1' }), item({ ordinal: 2, duplicate_of: 't2' })]),
      [], {});
    rows[1] = { ...rows[1], choice: 7, comment: ' аренда ' };
    const statement = { bank: 'kaspi' as const, account: '1234', since: '', covered_until: '', already_imported: 0, items: [] };
    const sent = toImport(statement, rows).items;
    expect(sent.map(i => [i.category_id, i.comment, i.duplicate_of])).toEqual([[null, null, 't1'], [7, 'аренда', null]]);
    expect(sent[0]).not.toHaveProperty('note');
  });
});
