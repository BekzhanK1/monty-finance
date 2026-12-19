const shortDate = new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'short' });

export function parseDay(iso: string): Date {
  const [y, m, d] = iso.split('-').map(Number);
  return new Date(y, m - 1, d);
}

export function rangeLabel(start: string, end: string): string {
  return `${shortDate.format(parseDay(start))} – ${shortDate.format(parseDay(end))}`;
}

/** Signed % change and whether it is good news (spending down is good, income up is good). */
export function delta(current: number, previous: number, upIsGood: boolean): { pct: number; good: boolean } | null {
  if (!previous) return null;
  const pct = Math.round(((current - previous) * 100) / previous);
  if (pct === 0) return { pct, good: true };
  return { pct, good: upIsGood ? pct > 0 : pct < 0 };
}

/** Compact axis ticks (no-break space so ticks never wrap): 1 250 000 → "1,3 млн", 45 000 → "45 тыс". */
export function compactTick(value: number): string {
  const abs = Math.abs(value);
  if (abs >= 1_000_000) return `${(value / 1_000_000).toLocaleString('ru-RU', { maximumFractionDigits: 1 })}\u00a0млн`;
  if (abs >= 1_000) return `${Math.round(value / 1_000).toLocaleString('ru-RU')}\u00a0тыс`;
  return value.toLocaleString('ru-RU');
}
