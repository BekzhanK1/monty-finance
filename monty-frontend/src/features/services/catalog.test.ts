import { describe, expect, it } from 'vitest';
import { FEATURES } from '../../lib/features';
import { SERVICES } from './catalog';

describe('SERVICES', () => {
  it('shows the journal only when it is switched on', () => {
    expect(SERVICES.some(s => s.key === 'journal')).toBe(FEATURES.journal);
  });

  it('keeps the services that are on', () => {
    expect(SERVICES.map(s => s.key)).toEqual(expect.arrayContaining(['budgets', 'kitchen', 'wardrobe']));
  });
});
