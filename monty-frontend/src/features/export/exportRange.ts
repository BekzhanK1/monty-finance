import type { TrendPoint } from '../analytics/types';

export type ExportChoice = 'current' | 'previous' | 'all' | 'custom';

export interface ExportRange {
  start_date?: string;
  end_date?: string;
}

/** The salary period to export, or `null` while the choice can't be turned into dates yet. */
export function exportRange(
  choice: ExportChoice,
  periods: TrendPoint[] | undefined,
  custom: { start: string; end: string },
): ExportRange | null {
  if (choice === 'all') return {};
  if (choice === 'custom') {
    if (!custom.start || !custom.end || custom.start > custom.end) return null;
    return { start_date: custom.start, end_date: custom.end };
  }
  const current = periods?.findIndex(p => p.is_current) ?? -1;
  const period = periods?.[choice === 'current' ? current : current - 1];
  return current >= 0 && period ? { start_date: period.start, end_date: period.end } : null;
}

/** Data rows in the exported table: every line but the header. */
export function rowCount(table: string): number {
  return Math.max(0, table.split('\n').filter(Boolean).length - 1);
}

/** Clipboard API where allowed; Telegram's Android WebView may refuse it, so fall back to a hidden textarea. */
export async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand('copy');
    area.remove();
    return ok;
  }
}

/** First and last local day of a month as `YYYY-MM-DD` (`month` is 0-based, like Date). */
export function monthDays(year: number, month: number): { start: string; end: string } {
  const pad = (n: number) => String(n).padStart(2, '0');
  const last = new Date(year, month + 1, 0).getDate();
  return { start: `${year}-${pad(month + 1)}-01`, end: `${year}-${pad(month + 1)}-${pad(last)}` };
}
