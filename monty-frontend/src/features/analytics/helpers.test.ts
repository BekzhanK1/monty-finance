import { describe, expect, it } from 'vitest';
import { compactTick, delta, rangeLabel } from './helpers';

describe('analytics helpers', () => {
  it('judges deltas by direction', () => {
    expect(delta(120, 100, false)).toEqual({ pct: 20, good: false });
    expect(delta(80, 100, false)).toEqual({ pct: -20, good: true });
    expect(delta(120, 100, true)).toEqual({ pct: 20, good: true });
    expect(delta(5, 0, true)).toBeNull();
  });

  it('formats labels', () => {
    expect(rangeLabel('2026-09-10', '2026-10-09')).toBe('10 сент. – 9 окт.');
    expect(compactTick(1_250_000)).toBe('1,3\u00a0млн');
    expect(compactTick(45_000)).toBe('45\u00a0тыс');
  });
});
