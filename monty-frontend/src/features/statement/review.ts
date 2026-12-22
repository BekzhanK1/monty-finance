import type { StatementImport, StatementItem, StatementParseResponse } from '../../types';

/** A category id, "not an expense", or nothing chosen yet. */
export type Choice = number | 'skip' | null;

export interface ReviewRow {
  key: string;
  item: StatementItem;
  choice: Choice;
}

export function toRows(items: StatementItem[]): ReviewRow[] {
  return items.map(item => ({
    key: [item.op_date, item.amount, item.kind, item.details, item.ordinal].join('|'),
    item,
    choice: item.skipped ? 'skip' : item.category_id,
  }));
}

/**
 * Sets one row's choice. A first decision also fills the undecided rows of the same counterparty and
 * direction, so ten transfers to one person take one tap; decided rows are never overwritten.
 */
export function choose(rows: ReviewRow[], key: string, choice: Choice): ReviewRow[] {
  const target = rows.find(r => r.key === key);
  if (!target) return rows;
  const spread = target.choice === null;
  return rows.map(r => {
    const same = r.item.details === target.item.details && r.item.kind === target.item.kind
      && r.item.amount > 0 === target.item.amount > 0;
    return r.key === key || (spread && same && r.choice === null) ? { ...r, choice } : r;
  });
}

/** Sections are fixed when the file is parsed: a row must not jump away while it is being edited. */
export function sections(rows: ReviewRow[], initial: ReviewRow[]) {
  const start = new Map(initial.map(r => [r.key, r.choice]));
  return {
    undecided: rows.filter(r => start.get(r.key) === null),
    suggested: rows.filter(r => typeof start.get(r.key) === 'number'),
    skipped: rows.filter(r => start.get(r.key) === 'skip'),
  };
}

export function toImport(statement: StatementParseResponse, rows: ReviewRow[]): StatementImport {
  return {
    bank: statement.bank,
    account: statement.account,
    covered_until: statement.covered_until,
    items: rows.map(({ item, choice }) => ({
      op_date: item.op_date,
      amount: item.amount,
      kind: item.kind,
      details: item.details,
      ordinal: item.ordinal,
      category_id: typeof choice === 'number' ? choice : null,
    })),
  };
}
