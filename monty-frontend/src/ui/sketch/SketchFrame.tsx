import { useMemo, type CSSProperties } from 'react';
import { Box } from '@mantine/core';
import { useElementSize } from '@mantine/hooks';
import { ellipseOutline, roughLoop, roundedRectOutline } from './geometry';
import { frameSeeds, type SketchMotion } from './motion';
import { Strokes } from './Strokes';

export interface SketchFrameProps {
  shape?: 'rect' | 'ellipse';
  /** Corner radius for `rect`, px. */
  radius?: number;
  seed?: number;
  color?: string;
  strokeWidth?: number;
  opacity?: number;
  motion?: SketchMotion;
  /** Pencil passes drawn on top of each other. */
  passes?: number;
  /** Grow the drawing past the parent's box, px (an ellipse needs room around a word). */
  outset?: number;
  /** Seconds before drawing starts (motion="draw"). */
  delay?: number;
  /** Known size, px: skips measuring (use for fixed-size icons in long lists). */
  size?: { width: number; height: number };
}

const PAD = 8;

function framePath(shape: 'rect' | 'ellipse', w: number, h: number, radius: number, seed: number): string {
  if (shape === 'ellipse') {
    // Small rings (icons) get a tighter hand, or the wobble swallows the circle.
    const small = Math.min(w, h) < 64;
    const loop = small ? { jitter: 0.5, overshoot: 0.1, drift: 1.2, step: 6 } : { jitter: 1.3, overshoot: 0.14, drift: 4, step: 14 };
    return roughLoop(ellipseOutline(w / 2, h / 2, w / 2, h / 2), { seed, ...loop });
  }
  return roughLoop(roundedRectOutline(w, h, radius), { seed, jitter: 0.9, step: 22 });
}

/**
 * A pencil outline over its parent's box (the parent needs `position: relative`).
 * It measures itself, so it fits any card, button or word it is dropped into.
 */
export function SketchFrame({
  shape = 'rect',
  radius = 16,
  seed = 1,
  color = 'var(--monty-pencil)',
  strokeWidth = 1.3,
  opacity = 0.5,
  motion = 'none',
  passes = 2,
  outset = 0,
  delay = 0,
  size,
}: SketchFrameProps) {
  const measured = useElementSize<HTMLDivElement>();
  const w = Math.round(size?.width ?? measured.width);
  const h = Math.round(size?.height ?? measured.height);
  const frames = useMemo(
    () => (w > 0 && h > 0 ? frameSeeds(seed, motion, passes).map(f => f.map(s => framePath(shape, w, h, radius, s))) : []),
    [w, h, seed, motion, passes, shape, radius],
  );
  const box: CSSProperties = { position: 'absolute', inset: -outset, pointerEvents: 'none' };

  return (
    <Box ref={size ? undefined : measured.ref} aria-hidden style={box}>
      {frames.length > 0 && (
        <svg
          width={w + 2 * PAD}
          height={h + 2 * PAD}
          viewBox={`${-PAD} ${-PAD} ${w + 2 * PAD} ${h + 2 * PAD}`}
          style={{ position: 'absolute', left: -PAD, top: -PAD, overflow: 'visible' }}
        >
          <Strokes frames={frames} look={{ color, width: strokeWidth, opacity }} motion={motion} delay={delay} />
        </svg>
      )}
    </Box>
  );
}
