import type { StatementImport, StatementItem, StatementParseResponse } from '../../types';

/** A category id, "do not count", or nothing chosen yet. */
export type Choice = number | 'skip' | null;

export interface ReviewRow {
  key: string;
  item: StatementItem;
  choice: Choice;
  /** The person's own name for the shop; empty = the bank's name. */
  comment: string;
  /** Our part in whole tenge when the payment was for several people; null = all of it. */
  share: number | null;
}

/** What a person decided about a row; a missing field keeps its value. */
export type Decision = Partial<Pick<ReviewRow, 'choice' | 'comment' | 'share'>>;

/** The whole operation in tenge, without the sign; rounded the way the server does it. */
export const fullTenge = (item: StatementItem) => Math.max(1, Math.round(Math.abs(item.amount) / 100));

/** Signed tenge that will be recorded. */
export const countedTenge = ({ item, share }: ReviewRow) => Math.sign(item.amount) * (share ?? fullTenge(item));

/** One card of the deck: every new operation of one counterparty, so five coffees take one swipe. */
export interface ReviewCard {
  id: string;
  rows: ReviewRow[];
}

export function toRows(items: StatementItem[]): ReviewRow[] {
  return items.map(item => ({
    key: [item.op_date, item.amount, item.kind, item.details, item.ordinal].join('|'),
    item,
    choice: item.skipped ? 'skip' : item.category_id,
    comment: item.comment ?? '',
    share: null,
  }));
}

/** Only what a person must see; a possible duplicate is always a card of its own. */
export function cardsToReview(rows: ReviewRow[]): ReviewCard[] {
  const cards = new Map<string, ReviewCard>();
  for (const row of rows.filter(r => r.item.review)) {
    const { kind, details, amount, note, duplicate_of } = row.item;
    // "Пополнение." and the like name nobody: such operations have nothing in common.
    const nameless = ['', kind].includes(details.replace(/[ .]+$/, ''));
    const id = nameless ? row.key : [kind, details, amount > 0, note, duplicate_of].join('|');
    const card = cards.get(id);
    if (card) card.rows.push(row);
    else cards.set(id, { id, rows: [row] });
  }
  return [...cards.values()];
}

/** For payments to one person that were for different things. */
export function splitCard(card: ReviewCard): ReviewCard[] {
  return card.rows.map(row => ({ id: row.key, rows: [row] }));
}

export function decide(rows: ReviewRow[], keys: string[], decision: Decision): ReviewRow[] {
  const chosen = new Set(keys);
  return rows.map(r => (chosen.has(r.key) ? { ...r, ...decision } : r));
}

/** Unfinished review of one shared file: row key → what was decided. */
export type Draft = Record<string, Decision>;

export function applyDraft(rows: ReviewRow[], draft: Draft): ReviewRow[] {
  return rows.map(r => (Object.hasOwn(draft, r.key) ? { ...r, ...draft[r.key] } : r));
}

/** Where to continue: a card split and left half-way comes back split. -1 = everything is decided. */
export function resumeCards(cards: ReviewCard[], draft: Draft): { cards: ReviewCard[]; start: number } {
  const done = (r: ReviewRow) => Object.hasOwn(draft, r.key);
  const deck = cards.flatMap(card => (card.rows.some(done) && !card.rows.every(done) ? splitCard(card) : [card]));
  return { cards: deck, start: deck.findIndex(card => !card.rows.every(done)) };
}

/** Sections come from the statement, not from the choice: a row must not jump away while it is edited. */
export function sections(rows: ReviewRow[]) {
  return {
    reviewed: rows.filter(r => r.item.review),
    known: rows.filter(r => !r.item.review && !r.item.skipped),
    skipped: rows.filter(r => !r.item.review && r.item.skipped),
  };
}

export function toImport(statement: StatementParseResponse, rows: ReviewRow[]): StatementImport {
  return {
    bank: statement.bank,
    account: statement.account,
    covered_until: statement.covered_until,
    items: rows.map(({ item, choice, comment, share }) => ({
      op_date: item.op_date,
      amount: item.amount,
      kind: item.kind,
      details: item.details,
      ordinal: item.ordinal,
      category_id: typeof choice === 'number' ? choice : null,
      comment: comment.trim() || null,
      share: typeof choice === 'number' ? share : null,
      duplicate_of: choice === 'skip' ? item.duplicate_of : null,
    })),
  };
}
