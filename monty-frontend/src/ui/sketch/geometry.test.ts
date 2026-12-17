import { describe, expect, it } from 'vitest';
import {
  ellipseOutline,
  roughArc,
  roughLine,
  roughLoop,
  roundedRectOutline,
  scribblePath,
  seededRandom,
  smoothPath,
} from './geometry';

const numbers = (d: string) => (d.match(/-?\d+(\.\d+)?/g) ?? []).map(Number);

describe('seededRandom', () => {
  it('repeats the same sequence for the same seed', () => {
    const a = seededRandom(7);
    const b = seededRandom(7);
    expect([a(), a(), a()]).toEqual([b(), b(), b()]);
  });

  it('stays within [0, 1)', () => {
    const rand = seededRandom(3);
    for (let i = 0; i < 200; i++) {
      const v = rand();
      expect(v).toBeGreaterThanOrEqual(0);
      expect(v).toBeLessThan(1);
    }
  });
});

describe('smoothPath', () => {
  it('starts at the first point and ends at the last', () => {
    const d = smoothPath([[0, 0], [10, 5], [20, 0]]);
    expect(d.startsWith('M0 0C')).toBe(true);
    expect(d.endsWith('20 0')).toBe(true);
  });

  it('is empty without points', () => {
    expect(smoothPath([])).toBe('');
  });
});

describe('roundedRectOutline', () => {
  it('walks the whole perimeter and stays on the box', () => {
    const box = roundedRectOutline(100, 40, 10);
    expect(box.length).toBeCloseTo(2 * 80 + 2 * 20 + 2 * Math.PI * 10, 5);
    for (let s = 0; s < box.length; s += 5) {
      const [x, y] = box.at(s);
      expect(x).toBeGreaterThanOrEqual(-0.001);
      expect(x).toBeLessThanOrEqual(100.001);
      expect(y).toBeGreaterThanOrEqual(-0.001);
      expect(y).toBeLessThanOrEqual(40.001);
    }
  });

  it('points the normal outward on the top edge', () => {
    const [nx, ny] = roundedRectOutline(100, 40, 10).normal(30);
    expect(nx).toBeCloseTo(0, 5);
    expect(ny).toBeCloseTo(-1, 5);
  });
});

describe('roughLoop', () => {
  it('is deterministic and changes with the seed', () => {
    const outline = ellipseOutline(50, 50, 40, 20);
    expect(roughLoop(outline, { seed: 1 })).toBe(roughLoop(outline, { seed: 1 }));
    expect(roughLoop(outline, { seed: 1 })).not.toBe(roughLoop(outline, { seed: 2 }));
  });

  it('stays close to the outline it traces', () => {
    const d = roughLoop(roundedRectOutline(200, 60, 16), { seed: 4, jitter: 1, drift: 2 });
    const xs = numbers(d).filter((_, i) => i % 2 === 0);
    expect(Math.min(...xs)).toBeGreaterThan(-6);
    expect(Math.max(...xs)).toBeLessThan(206);
  });
});

describe('open strokes', () => {
  it('draws a line between its ends', () => {
    const d = roughLine([0, 10], [100, 10], { seed: 1, jitter: 0 });
    expect(d).toMatch(/^M0 10C/);
    expect(d.endsWith('100 10')).toBe(true);
  });

  it('draws an arc of the requested radius', () => {
    const d = roughArc(50, 50, 40, [0, Math.PI / 2], { seed: 1, jitter: 0 });
    expect(d).toMatch(/^M90 50C/);
    expect(d.endsWith('50 90')).toBe(true);
  });

  it('keeps the underline within its width', () => {
    const xs = numbers(scribblePath(120, 6, 3)).filter((_, i) => i % 2 === 0);
    expect(Math.max(...xs)).toBeLessThanOrEqual(125);
    expect(Math.min(...xs)).toBeGreaterThanOrEqual(-5);
  });
});
