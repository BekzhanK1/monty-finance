import { describe, expect, it } from 'vitest';
import type { TrendPoint } from '../analytics/types';
import { exportRange, monthDays, rowCount } from './exportRange';

const period = (start: string, end: string, is_current: boolean) => ({ start, end, is_current }) as TrendPoint;
const periods = [period('2026-11-10', '2026-12-09', false), period('2026-12-10', '2027-01-09', true)];
const noDates = { start: '', end: '' };

describe('exportRange', () => {
  it('maps salary periods to their days', () => {
    expect(exportRange('current', periods, noDates)).toEqual({ start_date: '2026-12-10', end_date: '2027-01-09' });
    expect(exportRange('previous', periods, noDates)).toEqual({ start_date: '2026-11-10', end_date: '2026-12-09' });
  });

  it('sends no dates for the whole history', () => {
    expect(exportRange('all', undefined, noDates)).toEqual({});
  });

  it('waits for periods and for both custom days in order', () => {
    expect(exportRange('current', undefined, noDates)).toBeNull();
    expect(exportRange('custom', periods, { start: '2026-12-01', end: '' })).toBeNull();
    expect(exportRange('custom', periods, { start: '2026-12-05', end: '2026-12-01' })).toBeNull();
    expect(exportRange('custom', periods, { start: '2026-12-01', end: '2026-12-01' }))
      .toEqual({ start_date: '2026-12-01', end_date: '2026-12-01' });
  });
});

it('counts rows without the header', () => {
  expect(rowCount('Дата\tСумма\n')).toBe(0);
  expect(rowCount('Дата\tСумма\n2026-12-01\t100\n2026-12-02\t200\n')).toBe(2);
});

it('gives the last day of the month', () => {
  expect(monthDays(2026, 1)).toEqual({ start: '2026-02-01', end: '2026-02-28' });
  expect(monthDays(2026, 11)).toEqual({ start: '2026-12-01', end: '2026-12-31' });
});
