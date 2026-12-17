/*
 * Monty, the mascot — the single source of truth for the character.
 *
 * Monty is a small pearl planet with a ring. Four moons ride the ring, one per service:
 * money, kitchen, journal and wardrobe. A new service is one more moon.
 *
 * The same definitions drive three outputs:
 *   - the React <Monty> component (SVG string + CSS keyframes generated below),
 *   - standalone animated .svg files (SVG with the CSS embedded),
 *   - GIF/PNG exports (scripts/export-monty.ts samples `poseAt` frame by frame).
 *
 * Pure TypeScript; its only import is the pure stroke geometry (with a .ts extension),
 * so Node can still run it directly for the export script.
 */

import { ellipseOutline, roughLoop, seededRandom, smoothPath, type Point } from '../../ui/sketch/geometry.ts';

export const MONTY_MOODS = ['idle', 'happy', 'celebrate', 'worried', 'sleepy', 'thinking'] as const;
export type MontyMood = (typeof MONTY_MOODS)[number];

export const MONTY_MOOD_LABELS: Record<MontyMood, string> = {
  idle: 'Монти спокоен',
  happy: 'Монти радуется',
  celebrate: 'Монти празднует',
  worried: 'Монти волнуется',
  sleepy: 'Монти спит',
  thinking: 'Монти думает',
};

/** Brand palette: graphite ink, persimmon ring, warm pearl (matches theme/tokens.css). */
export const MONTY_COLORS = {
  ink: '#29241f',
  accent: '#c4572e',
  deep: '#9c3f1e',
  lavender: '#e3d3bb',
  sky: '#f2dfd2',
  spark: '#c4572e',
  blush: '#efa08a',
} as const;

/** One moon per service, left to right along the front of the ring. */
const MOONS = [
  { color: '#e2a72e', angle: 145 }, // money
  { color: '#d9693a', angle: 112 }, // kitchen
  { color: '#9a6fd0', angle: 68 }, // journal
  { color: '#c9508f', angle: 35 }, // wardrobe
] as const;

/* ------------------------------------------------------------------ */
/* Geometry (200×200 viewBox)                                          */
/* ------------------------------------------------------------------ */

const CX = 100;
const CY = 96;
const PLANET_R = 54;
const RING_RX = 92;
const RING_RY = 21;
/** Resting tilt of the ring, degrees. */
const RING_TILT = -14;

/* ------------------------------------------------------------------ */
/* Animation model                                                     */
/* ------------------------------------------------------------------ */

type Part = 'all' | 'shadow' | 'ringBack' | 'ringFront' | 'planet' | 'eyes' | 'fx';

export interface Pose {
  tx?: number;
  ty?: number;
  /** degrees */
  r?: number;
  sx?: number;
  sy?: number;
  o?: number;
}
type Keyframe = [offset: number, pose: Pose];
interface Anim {
  /** seconds; every duration divides LOOP_S so exported GIFs loop seamlessly */
  dur: number;
  frames: Keyframe[];
}
export type PoseMap = Partial<Record<Part, Pose>>;

/** Length of one full loop for every mood, in seconds. */
export const LOOP_S = 3;

/** Pivot of each part, in the 200×200 viewBox. */
const ORIGIN: Record<Part, [number, number]> = {
  all: [CX, 176],
  shadow: [CX, 178],
  ringBack: [CX, CY],
  ringFront: [CX, CY],
  planet: [CX, CY + PLANET_R],
  eyes: [CX, 88],
  fx: [170, 36],
};

const PART_CLASS: Record<Part, string> = {
  all: 'm-all',
  shadow: 'm-shadow',
  ringBack: 'm-ring-back',
  ringFront: 'm-ring-front',
  planet: 'm-planet',
  eyes: 'm-eyes',
  fx: 'm-fx',
};

const breathe: Anim = { dur: 3, frames: [[0, { sy: 1 }], [0.5, { sy: 1.025, sx: 0.99 }], [1, { sy: 1 }]] };
const float = (dur: number, lift: number): Anim => ({
  dur,
  frames: [[0, { ty: 0 }], [0.5, { ty: -lift }], [1, { ty: 0 }]],
});
/** The floor shadow shrinks while Monty floats up. */
const floatShadow = (dur: number): Anim => ({
  dur,
  frames: [[0, { sx: 1, o: 1 }], [0.5, { sx: 0.92, o: 0.75 }], [1, { sx: 1, o: 1 }]],
});
const tilt = (dur: number, from: number, to: number): Anim => ({
  dur,
  frames: [[0, { r: from }], [0.5, { r: to }], [1, { r: from }]],
});
const held = (pose: Pose): Anim => ({ dur: 3, frames: [[0, pose], [1, pose]] });
/** Both halves of the ring always move together. */
const ring = (anim: Anim) => ({ ringBack: anim, ringFront: anim });
const blink: Anim = {
  dur: 3,
  frames: [[0, { sy: 1 }], [0.86, { sy: 1 }], [0.9, { sy: 0.1 }], [0.94, { sy: 1 }], [1, { sy: 1 }]],
};

const ANIMS: Record<MontyMood, Partial<Record<Part, Anim>>> = {
  idle: {
    all: float(3, 3),
    shadow: floatShadow(3),
    planet: breathe,
    ...ring(tilt(3, -2, 3)),
    eyes: blink,
  },
  happy: {
    all: float(1.5, 4),
    shadow: floatShadow(1.5),
    ...ring(tilt(1.5, -5, 6)),
    fx: {
      dur: 1.5,
      frames: [[0, { sx: 0.85, sy: 0.85, o: 0.7 }], [0.18, { sx: 1.15, sy: 1.15, o: 1 }], [0.36, { sx: 1, sy: 1, o: 1 }], [1, { sx: 0.85, sy: 0.85, o: 0.7 }]],
    },
  },
  celebrate: {
    all: {
      dur: 1,
      frames: [
        [0, { ty: 0, sy: 1, sx: 1 }],
        [0.12, { ty: 0, sy: 0.9, sx: 1.06 }],
        [0.4, { ty: -20, sy: 1.06, sx: 0.97 }],
        [0.68, { ty: 0, sy: 0.93, sx: 1.04 }],
        [0.82, { ty: 0, sy: 1, sx: 1 }],
        [1, { ty: 0, sy: 1, sx: 1 }],
      ],
    },
    shadow: {
      dur: 1,
      frames: [[0, { sx: 1, o: 1 }], [0.12, { sx: 1.05, o: 1 }], [0.4, { sx: 0.7, o: 0.5 }], [0.68, { sx: 1.05, o: 1 }], [1, { sx: 1, o: 1 }]],
    },
    ...ring(tilt(0.5, -9, 9)),
    fx: { dur: 1, frames: [[0, { r: -4, sx: 0.95, sy: 0.95 }], [0.5, { r: 4, sx: 1.08, sy: 1.08 }], [1, { r: -4, sx: 0.95, sy: 0.95 }]] },
  },
  worried: {
    all: {
      dur: 3,
      frames: [[0, { tx: 0 }], [0.04, { tx: -1.2 }], [0.08, { tx: 1.2 }], [0.12, { tx: -1 }], [0.16, { tx: 0.8 }], [0.2, { tx: 0 }], [1, { tx: 0 }]],
    },
    planet: breathe,
    // The ring droops when Monty is worried.
    ...ring(held({ r: 8 })),
    eyes: blink,
    fx: { dur: 1.5, frames: [[0, { ty: -2, o: 0 }], [0.2, { ty: 0, o: 1 }], [0.8, { ty: 7, o: 1 }], [1, { ty: 9, o: 0 }]] },
  },
  sleepy: {
    all: { dur: 3, frames: [[0, { ty: 0 }], [0.5, { ty: 2 }], [1, { ty: 0 }]] },
    planet: { dur: 3, frames: [[0, { sy: 1 }], [0.5, { sy: 1.045, sx: 0.985 }], [1, { sy: 1 }]] },
    ...ring(tilt(3, 9, 11)),
    fx: { dur: 3, frames: [[0, { ty: 6, tx: -3, o: 0 }], [0.25, { ty: 2, tx: -1, o: 1 }], [0.8, { ty: -6, tx: 2, o: 1 }], [1, { ty: -9, tx: 3, o: 0 }]] },
  },
  thinking: {
    all: float(3, 2),
    shadow: floatShadow(3),
    ...ring(tilt(3, -8, -4)),
    eyes: blink,
    fx: { dur: 1.5, frames: [[0, { sx: 0.96, sy: 0.96 }], [0.5, { sx: 1.05, sy: 1.05 }], [1, { sx: 0.96, sy: 0.96 }]] },
  },
};

const ease = (x: number) => 0.5 - 0.5 * Math.cos(Math.PI * x);
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const DEFAULT: Required<Pose> = { tx: 0, ty: 0, r: 0, sx: 1, sy: 1, o: 1 };
const full = (p: Pose): Required<Pose> => ({ ...DEFAULT, ...p });

function sample(anim: Anim, tSeconds: number): Required<Pose> {
  const phase = ((tSeconds % anim.dur) + anim.dur) % anim.dur / anim.dur;
  const frames = anim.frames;
  for (let i = 0; i < frames.length - 1; i++) {
    const [o0, p0] = frames[i];
    const [o1, p1] = frames[i + 1];
    if (phase >= o0 && phase <= o1) {
      const k = o1 === o0 ? 0 : ease((phase - o0) / (o1 - o0));
      const a = full(p0);
      const b = full(p1);
      return {
        tx: lerp(a.tx, b.tx, k),
        ty: lerp(a.ty, b.ty, k),
        r: lerp(a.r, b.r, k),
        sx: lerp(a.sx, b.sx, k),
        sy: lerp(a.sy, b.sy, k),
        o: lerp(a.o, b.o, k),
      };
    }
  }
  return full(frames[frames.length - 1][1]);
}

/** Every part's pose at `t` seconds into the loop (used by the frame exporter). */
export function poseAt(mood: MontyMood, t: number): PoseMap {
  const out: PoseMap = {};
  for (const [part, anim] of Object.entries(ANIMS[mood]) as [Part, Anim][]) out[part] = sample(anim, t);
  return out;
}

const n = (v: number) => Math.round(v * 1000) / 1000;

function cssTransform(p: Required<Pose>): string {
  return `translate(${n(p.tx)}px, ${n(p.ty)}px) rotate(${n(p.r)}deg) scale(${n(p.sx)}, ${n(p.sy)})`;
}

/** Keyframes + selectors for every mood; scope is the root class of the <svg>. */
export function montyCss(scope = '.monty'): string {
  const out: string[] = [];
  for (const part of Object.keys(ORIGIN) as Part[]) {
    const [x, y] = ORIGIN[part];
    out.push(`${scope} .${PART_CLASS[part]}{transform-box:view-box;transform-origin:${x}px ${y}px}`);
  }
  for (const mood of MONTY_MOODS) {
    for (const [part, anim] of Object.entries(ANIMS[mood]) as [Part, Anim][]) {
      const name = `monty-${mood}-${part}`;
      const steps = anim.frames
        .map(([o, p]) => {
          const f = full(p);
          return `${n(o * 100)}%{transform:${cssTransform(f)};opacity:${n(f.o)}}`;
        })
        .join('');
      out.push(`@keyframes ${name}{${steps}}`);
      out.push(
        `${scope}[data-mood="${mood}"] .${PART_CLASS[part]}{animation:${name} ${anim.dur}s ease-in-out infinite}`,
      );
    }
  }
  // Pencil outlines "boil": three drawings swap ~6 times a second.
  out.push('@keyframes monty-pencil{0%,33.3%{opacity:1}33.4%,100%{opacity:0}}');
  out.push(`${scope} .m-boil>g{animation:monty-pencil .5s linear infinite}`);
  out.push(`${scope} .m-boil>g:nth-child(2){animation-delay:-.1667s}`);
  out.push(`${scope} .m-boil>g:nth-child(3){animation-delay:-.3333s}`);
  const still = `${scope} *{animation:none!important}${scope} .m-boil>g+g{display:none}`;
  out.push(`${scope}.monty-still *{animation:none!important}${scope}.monty-still .m-boil>g+g{display:none}`);
  out.push(`@media (prefers-reduced-motion: reduce){${still}}`);
  return out.join('\n');
}

/* ------------------------------------------------------------------ */
/* Artwork                                                             */
/* ------------------------------------------------------------------ */

const C = MONTY_COLORS;

function face(mood: MontyMood): string {
  const line = (w = 4.6) => `fill="none" stroke="${C.ink}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"`;
  const stroke = line();
  const happyEyes = `<path d="M73 90 Q82 78 91 90" ${stroke}/><path d="M109 90 Q118 78 127 90" ${stroke}/>`;
  const openEye = (cx: number, cy: number, rx = 6, ry = 7.6) =>
    `<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="${C.ink}"/>` +
    `<circle cx="${cx + 2}" cy="${cy - 2.6}" r="2.1" fill="#fff"/>`;
  const openEyes = (dx = 0, dy = 0, rx?: number, ry?: number) =>
    `<g class="m-eyes">${openEye(82 + dx, 88 + dy, rx, ry)}${openEye(118 + dx, 88 + dy, rx, ry)}</g>`;
  const blush = (o: number) =>
    `<ellipse cx="70" cy="102" rx="8" ry="4.5" fill="${C.blush}" opacity="${o}"/>` +
    `<ellipse cx="130" cy="102" rx="8" ry="4.5" fill="${C.blush}" opacity="${o}"/>`;

  switch (mood) {
    case 'happy':
      return happyEyes + `<path d="M90 100 Q100 111 110 100" ${line(3.6)}/>` + blush(0.42);
    case 'celebrate':
      return (
        happyEyes +
        blush(0.5) +
        `<path d="M89 99 Q100 117 111 99 Z" fill="${C.ink}" stroke="${C.ink}" stroke-width="2.4" stroke-linejoin="round"/>` +
        `<path d="M94 106 Q100 111 106 106 Q100 104 94 106 Z" fill="#ff7aa8"/>`
      );
    case 'worried':
      return (
        openEyes(0, 2, 5.4, 6.8) +
        `<path d="M71 79 L89 73" ${line(3.2)}/><path d="M129 79 L111 73" ${line(3.2)}/>` +
        `<path d="M89 107 q5.5 -4 11 0 q5.5 4 11 0" ${line(3)}/>` +
        blush(0.18)
      );
    case 'sleepy':
      return (
        `<path d="M74 88 Q82 95 90 88" ${line(4)}/><path d="M110 88 Q118 95 126 88" ${line(4)}/>` +
        blush(0.32) +
        `<ellipse cx="100" cy="103" rx="3" ry="2.4" fill="${C.ink}" opacity=".85"/>`
      );
    case 'thinking':
      return openEyes(3, -3) + `<path d="M95 104 L106 102" ${line(3)}/>` + blush(0.22);
    case 'idle':
    default:
      return openEyes() + `<path d="M93 101 Q100 107 107 101" ${line(3.4)}/>` + blush(0.3);
  }
}

function fx(mood: MontyMood): string {
  const spark = `fill="none" stroke="${C.spark}" stroke-width="5.5" stroke-linecap="round"`;
  switch (mood) {
    case 'happy':
      return `<g class="m-fx"><path d="M170 22 L164 37" ${spark}/><path d="M176 46 L189 39" ${spark}/></g>`;
    case 'celebrate': {
      const bits = [
        `<rect x="30" y="34" width="8" height="5" rx="1.5" fill="#ffb547" transform="rotate(-25 34 36)"/>`,
        `<rect x="184" y="128" width="8" height="5" rx="1.5" fill="#29c5a6" transform="rotate(30 188 130)"/>`,
        `<circle cx="52" cy="18" r="3.4" fill="#ff7aa8"/>`,
        `<circle cx="150" cy="16" r="3" fill="${C.spark}"/>`,
        `<rect x="14" y="66" width="7" height="4.5" rx="1.5" fill="${C.spark}" transform="rotate(20 17 68)"/>`,
        `<path d="M170 22 L164 37" ${spark}/><path d="M176 46 L189 39" ${spark}/>`,
        // a coin, because this is still about money
        `<g transform="translate(30 154)"><circle r="9" fill="#ffc94a" stroke="#e6a417" stroke-width="2"/><path d="M-3.5 -4 h7 M-3.5 -1 h7 M0 -1 v6" stroke="#b07a00" stroke-width="1.8" stroke-linecap="round"/></g>`,
      ];
      return `<g class="m-fx">${bits.join('')}</g>`;
    }
    case 'worried':
      return `<g class="m-fx"><path d="M160 26 C 160 26, 153 36, 153 40.5 A 7 7 0 0 0 167 40.5 C 167 36, 160 26, 160 26 Z" fill="#9cc3ff" stroke="#6f9cf0" stroke-width="1.5"/><ellipse cx="157.5" cy="39" rx="1.6" ry="2.6" fill="#fff" opacity=".9"/></g>`;
    case 'sleepy': {
      const z = (x: number, y: number, s: number, o: number) =>
        `<path d="M${x} ${y} h${s} l${-s} ${s * 1.1} h${s}" fill="none" stroke="${C.accent}" stroke-width="${2.2 + s / 10}" stroke-linecap="round" stroke-linejoin="round" opacity="${o}"/>`;
      return `<g class="m-fx">${z(154, 40, 8, 0.6)}${z(166, 22, 11, 0.8)}${z(179, 2, 13, 1)}</g>`;
    }
    case 'thinking':
      return (
        `<g class="m-fx">` +
        `<circle cx="150" cy="52" r="3.2" fill="#fff" stroke="${C.lavender}" stroke-width="2"/>` +
        `<circle cx="160" cy="40" r="5" fill="#fff" stroke="${C.lavender}" stroke-width="2"/>` +
        `<ellipse cx="178" cy="22" rx="16" ry="12" fill="#fff" stroke="${C.lavender}" stroke-width="2"/>` +
        `<circle cx="171" cy="22" r="2.2" fill="${C.accent}"/><circle cx="178" cy="22" r="2.2" fill="${C.accent}"/><circle cx="185" cy="22" r="2.2" fill="${C.accent}"/>` +
        `</g>`
      );
    default:
      return '';
  }
}

/* ------------------------------------------------------------------ */
/* Pencil outlines                                                     */
/* ------------------------------------------------------------------ */

const pencilStroke = (width: number, opacity = 1) =>
  `fill="none" stroke="${MONTY_COLORS.ink}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"${opacity < 1 ? ` opacity="${opacity}"` : ''}`;

/** One drawing per boil frame; with a single frame it is a plain still group. */
function boiled(frames: number, draw: (frame: number) => string): string {
  const groups = Array.from({ length: frames }, (_, k) => `<g>${draw(k)}</g>`).join('');
  return frames > 1 ? `<g class="m-boil">${groups}</g>` : groups;
}

/** Half of the ring's edge, traced by hand. */
function ringEdge(top: boolean, seed: number): string {
  const rand = seededRandom(seed);
  const points: Point[] = [];
  for (let i = 0; i <= 16; i++) {
    const a = (top ? Math.PI : 0) + (i / 16) * Math.PI;
    const j = (rand() - 0.5) * 1.8;
    points.push([CX + (RING_RX + 5 + j) * Math.cos(a), CY + (RING_RY + 5 + j) * Math.sin(a)]);
  }
  return `<path d="${smoothPath(points)}" ${pencilStroke(1.3, top ? 0.45 : 0.8)}/>`;
}

function planetOutline(frames: number): string {
  const outline = ellipseOutline(CX, CY, PLANET_R, PLANET_R);
  return boiled(frames, k =>
    `<path d="${roughLoop(outline, { seed: 11 + k * 7, jitter: 1.1, overshoot: 0.08, drift: 2.5, step: 12 })}" ${pencilStroke(2.2)}/>` +
    `<path d="${roughLoop(outline, { seed: 14 + k * 7, jitter: 1.4, overshoot: 0.05, drift: 2, step: 12 })}" ${pencilStroke(1, 0.5)}/>`,
  );
}

/** Half of the ring as a band: the back half (`top`) sits behind the planet, the front half over it. */
function ringHalf(ref: (name: string) => string, top: boolean, frames: number): string {
  const d = `M${CX - RING_RX} ${CY} A${RING_RX} ${RING_RY} 0 0 ${top ? 1 : 0} ${CX + RING_RX} ${CY}`;
  const band = `<path d="${d}" fill="none" stroke="${ref('ring')}" stroke-width="10" stroke-linecap="round"${top ? ' opacity=".8"' : ''}/>`;
  const shine = `<path d="${d}" fill="none" stroke="#fbe9dc" stroke-width="2.4" stroke-linecap="round" opacity="${top ? 0.35 : 0.7}"/>`;
  const edge = boiled(frames, k => ringEdge(top, (top ? 31 : 37) + k * 7));
  return `<g transform="rotate(${RING_TILT} ${CX} ${CY})">${band}${shine}${edge}${top ? '' : moons(frames)}</g>`;
}

function moons(frames: number): string {
  const spots = MOONS.map(({ color, angle }) => {
    const a = (angle * Math.PI) / 180;
    return { color, x: n(CX + RING_RX * Math.cos(a)), y: n(CY + RING_RY * Math.sin(a)) };
  });
  const fills = spots
    .map(({ color, x, y }) => `<circle cx="${x}" cy="${y}" r="7.5" fill="${color}"/><circle cx="${n(x - 2.4)}" cy="${n(y - 2.4)}" r="2" fill="#fff" opacity=".8"/>`)
    .join('');
  const outlines = boiled(frames, k =>
    spots.map(({ x, y }, i) => `<path d="${roughLoop(ellipseOutline(x, y, 8, 8), { seed: 41 + i + k * 7, jitter: 0.6, overshoot: 0.15, drift: 1.5, step: 6 })}" ${pencilStroke(1.3)}/>`).join(''),
  );
  return fills + outlines;
}

function transformAttr(part: Part, pose?: Pose): string {
  if (!pose) return '';
  const p = full(pose);
  const [ox, oy] = ORIGIN[part];
  const t = `translate(${n(ox + p.tx)} ${n(oy + p.ty)}) rotate(${n(p.r)}) scale(${n(p.sx)} ${n(p.sy)}) translate(${-ox} ${-oy})`;
  return ` transform="${t}"${p.o !== 1 ? ` opacity="${n(p.o)}"` : ''}`;
}

export interface MontySvgOptions {
  mood?: MontyMood;
  /** Unique prefix for gradient ids — needed when several Montys share a page. */
  id?: string;
  /** Freeze every part in this pose (frame export). Omit to let CSS animate. */
  pose?: PoseMap;
  /** Embed the keyframes so the file animates on its own (standalone .svg). */
  embedCss?: boolean;
  /** Override the viewBox, e.g. a tight crop for avatars. */
  viewBox?: string;
  /** Solid background fill, e.g. for GIFs. */
  background?: string;
  /** Draw the soft floor shadow. */
  shadow?: boolean;
  /** Draw the mood's effects (sparkles, Zs, bubble…). */
  fx?: boolean;
  width?: number | string;
  height?: number | string;
  still?: boolean;
}

/** The full character as an SVG string. */
export function montySvg(opts: MontySvgOptions = {}): string {
  const mood = opts.mood ?? 'idle';
  const id = opts.id ?? 'monty';
  const pose = opts.pose;
  const viewBox = opts.viewBox ?? '0 0 200 200';
  const [vx, vy, vw, vh] = viewBox.split(/\s+/).map(Number);
  const g = (part: Part, inner: string) => `<g class="${PART_CLASS[part]}"${transformAttr(part, pose?.[part])}>${inner}</g>`;
  const ref = (name: string) => `url(#${id}-${name})`;
  // A frozen pose or a still Monty gets one pencil drawing; a live one boils through three.
  const frames = pose || opts.still ? 1 : 3;

  let faceMarkup = face(mood);
  // In a frozen pose the eyes are a nested group in the face markup; patch it there instead.
  if (pose?.eyes) faceMarkup = faceMarkup.replace('<g class="m-eyes">', `<g class="m-eyes"${transformAttr('eyes', pose.eyes)}>`);
  let fxMarkup = opts.fx === false ? '' : fx(mood);
  if (pose?.fx && fxMarkup) fxMarkup = fxMarkup.replace('<g class="m-fx">', `<g class="m-fx"${transformAttr('fx', pose.fx)}>`);

  const defs = `<defs>
<radialGradient id="${id}-planet" cx="40%" cy="32%" r="75%"><stop offset="0" stop-color="#ffffff"/><stop offset=".55" stop-color="#fff8ec"/><stop offset="1" stop-color="#ead9c0"/></radialGradient>
<linearGradient id="${id}-ring" gradientUnits="userSpaceOnUse" x1="${CX - RING_RX}" y1="0" x2="${CX + RING_RX}" y2="0"><stop offset="0" stop-color="#e39b7b"/><stop offset=".5" stop-color="${C.accent}"/><stop offset="1" stop-color="${C.deep}"/></linearGradient>
<radialGradient id="${id}-shadow"><stop offset="0" stop-color="${C.accent}" stop-opacity=".28"/><stop offset="1" stop-color="${C.accent}" stop-opacity="0"/></radialGradient>
</defs>`;

  const planet = g(
    'planet',
    `<circle cx="${CX}" cy="${CY}" r="${PLANET_R}" fill="${ref('planet')}"/>` +
      // soft rim light and two shallow craters
      `<path d="M60 76 A46 46 0 0 1 84 50" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".8"/>` +
      `<circle cx="134" cy="120" r="7" fill="${C.lavender}" opacity=".55"/>` +
      `<circle cx="147" cy="100" r="4" fill="${C.lavender}" opacity=".5"/>` +
      planetOutline(frames) +
      faceMarkup,
  );

  const shadow =
    opts.shadow === false
      ? ''
      : g('shadow', `<ellipse cx="${CX}" cy="178" rx="52" ry="7" fill="${ref('shadow')}"/>`);

  const bg = opts.background ? `<rect x="${vx}" y="${vy}" width="${vw}" height="${vh}" fill="${opts.background}"/>` : '';
  const css = opts.embedCss ? `<style>${montyCss('.monty')}</style>` : '';
  const size = `${opts.width !== undefined ? ` width="${opts.width}"` : ''}${opts.height !== undefined ? ` height="${opts.height}"` : ''}`;
  const cls = `monty${opts.still ? ' monty-still' : ''}`;

  return (
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${viewBox}"${size} class="${cls}" data-mood="${mood}">` +
    css +
    defs +
    bg +
    shadow +
    g('all', g('ringBack', ringHalf(ref, true, frames)) + planet + g('ringFront', ringHalf(ref, false, frames)) + fxMarkup) +
    `</svg>`
  );
}

/** Square crop around planet and ring — avatars, favicons, list icons. */
export const MONTY_HEAD_VIEWBOX = '22 18 164 164';
