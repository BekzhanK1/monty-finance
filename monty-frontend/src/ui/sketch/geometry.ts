/*
 * Hand-drawn stroke geometry: SVG path strings that look like a pencil went round a shape,
 * a little off and past the start. Pure and deterministic (same seed → same path), with no
 * imports, so the mascot artwork (brand/monty/art.ts) and its Node exporter can use it too.
 */

export type Point = readonly [number, number];

/** Small seeded PRNG (mulberry32): the same seed draws the same wobble on every render. */
export function seededRandom(seed: number): () => number {
  let a = (seed * 9301 + 49297) | 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const r1 = (v: number) => Math.round(v * 10) / 10;

/** A smooth curve through the points (Catmull-Rom turned into cubic Béziers). */
export function smoothPath(points: readonly Point[]): string {
  if (points.length === 0) return '';
  let d = `M${r1(points[0][0])} ${r1(points[0][1])}`;
  for (let i = 0; i < points.length - 1; i++) {
    const p0 = points[i - 1] ?? points[i];
    const p1 = points[i];
    const p2 = points[i + 1];
    const p3 = points[i + 2] ?? p2;
    const c1x = p1[0] + (p2[0] - p0[0]) / 6;
    const c1y = p1[1] + (p2[1] - p0[1]) / 6;
    const c2x = p2[0] - (p3[0] - p1[0]) / 6;
    const c2y = p2[1] - (p3[1] - p1[1]) / 6;
    d += `C${r1(c1x)} ${r1(c1y)} ${r1(c2x)} ${r1(c2y)} ${r1(p2[0])} ${r1(p2[1])}`;
  }
  return d;
}

/** A closed outline as arc length → point and outward normal. */
export interface Outline {
  length: number;
  at: (s: number) => Point;
  normal: (s: number) => Point;
}

export interface LoopOptions {
  seed: number;
  /** Wobble, px. */
  jitter?: number;
  /** How far past the start the pencil goes, as a share of the outline. */
  overshoot?: number;
  /** How much the loop drifts outward from start to end, px. */
  drift?: number;
  /** Distance between sampled points, px. */
  step?: number;
}

/** Trace an outline by hand: random start, wavy line, overshoot past the start. */
export function roughLoop(outline: Outline, { seed, jitter = 1, overshoot = 0.06, drift = 2, step = 16 }: LoopOptions): string {
  const rand = seededRandom(seed);
  const start = rand() * outline.length;
  const total = outline.length * (1 + overshoot);
  const n = Math.max(8, Math.ceil(total / step));
  const phase = rand() * Math.PI * 2;
  const waves = 2 + Math.floor(rand() * 2);
  const points: Point[] = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const s = (start + t * total) % outline.length;
    const [x, y] = outline.at(s);
    const [nx, ny] = outline.normal(s);
    const off = (rand() - 0.5) * 1.2 * jitter + Math.sin(t * Math.PI * 2 * waves + phase) * jitter + (t - 0.5) * drift;
    points.push([x + nx * off, y + ny * off]);
  }
  return smoothPath(points);
}

/** Ellipse centred at (cx, cy). */
export function ellipseOutline(cx: number, cy: number, rx: number, ry: number): Outline {
  const length = Math.PI * (rx + ry);
  const angle = (s: number) => (s / length) * Math.PI * 2;
  return {
    length,
    at: s => [cx + rx * Math.cos(angle(s)), cy + ry * Math.sin(angle(s))],
    normal: s => {
      const a = angle(s);
      const nx = Math.cos(a) / rx;
      const ny = Math.sin(a) / ry;
      const m = Math.hypot(nx, ny) || 1;
      return [nx / m, ny / m];
    },
  };
}

/** Rounded rectangle from (0, 0) to (w, h), traced clockwise from the top-left corner's end. */
export function roundedRectOutline(w: number, h: number, radius: number): Outline {
  const r = Math.max(0, Math.min(radius, w / 2, h / 2));
  const quarter = (Math.PI * r) / 2;
  const segments = [w - 2 * r, quarter, h - 2 * r, quarter, w - 2 * r, quarter, h - 2 * r, quarter];
  const length = segments.reduce((a, b) => a + b, 0);
  const corners: Point[] = [[w - r, r], [w - r, h - r], [r, h - r], [r, r]];
  const at = (s: number): Point => {
    let i = 0;
    let rest = ((s % length) + length) % length;
    while (i < 7 && rest > segments[i]) rest -= segments[i++];
    const side = Math.floor(i / 2);
    if (i % 2 === 1) {
      const [cx, cy] = corners[side];
      const a = -Math.PI / 2 + side * (Math.PI / 2) + (quarter ? rest / quarter : 0) * (Math.PI / 2);
      return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
    }
    const sides: Point[] = [[r + rest, 0], [w, r + rest], [w - r - rest, h], [0, h - r - rest]];
    return sides[side];
  };
  const normal = (s: number): Point => {
    const [ax, ay] = at(s - 0.5);
    const [bx, by] = at(s + 0.5);
    const m = Math.hypot(bx - ax, by - ay) || 1;
    return [(by - ay) / m, -(bx - ax) / m];
  };
  return { length, at, normal };
}

/** A wobbly straight-ish line; `bow` bends it in the middle. */
export function roughLine(from: Point, to: Point, { seed, jitter = 0.8, bow = 0 }: { seed: number; jitter?: number; bow?: number }): string {
  const rand = seededRandom(seed);
  const [x1, y1] = from;
  const [x2, y2] = to;
  const len = Math.hypot(x2 - x1, y2 - y1) || 1;
  const n = Math.max(3, Math.ceil(len / 28));
  const nx = -(y2 - y1) / len;
  const ny = (x2 - x1) / len;
  const points: Point[] = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const off = (rand() - 0.5) * 2 * jitter + Math.sin(t * Math.PI) * bow;
    points.push([x1 + (x2 - x1) * t + nx * off, y1 + (y2 - y1) * t + ny * off]);
  }
  return smoothPath(points);
}

/** Part of a circle from angle a0 to a1 (radians, 0 = 3 o'clock, clockwise on screen). */
export function roughArc(cx: number, cy: number, radius: number, [a0, a1]: readonly [number, number], { seed, jitter = 0.8 }: { seed: number; jitter?: number }): string {
  const rand = seededRandom(seed);
  const n = Math.max(6, Math.ceil(Math.abs(a1 - a0) / 0.3));
  const points: Point[] = [];
  for (let i = 0; i <= n; i++) {
    const a = a0 + (a1 - a0) * (i / n);
    const r = radius + (rand() - 0.5) * 2 * jitter;
    points.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]);
  }
  return smoothPath(points);
}

/** A marker underline under a word: a stroke to the right, then a shorter one back. */
export function scribblePath(width: number, y: number, seed: number): string {
  const rand = seededRandom(seed);
  const j = () => (rand() - 0.5) * 1.6;
  return smoothPath([
    [0, y + 1 + j()],
    [width * 0.3, y + j()],
    [width * 0.65, y - 1 + j()],
    [width, y - 2.5],
    [width * 0.8, y + 2.5 + j()],
    [width * 0.5, y + 3.5 + j()],
    [width * 0.16, y + 5 + j()],
  ]);
}
