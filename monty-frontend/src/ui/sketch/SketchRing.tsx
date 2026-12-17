import { useMemo, type ReactNode } from 'react';
import { Box } from '@mantine/core';
import { ellipseOutline, roughArc, roughLoop } from './geometry';
import { Strokes } from './Strokes';

interface SketchRingProps {
  size: number;
  /** 0–100. */
  value: number;
  color: string;
  seed?: number;
  /** Shown in the middle. */
  children?: ReactNode;
  label: string;
}

/** A ring progress drawn by hand: faint pencil circle, marker arc on top. */
export function SketchRing({ size, value, color, seed = 1, children, label }: SketchRingProps) {
  const paths = useMemo(() => {
    const c = size / 2;
    const r = size / 2 - 6;
    const a0 = -Math.PI / 2;
    const a1 = a0 + (Math.max(0, Math.min(100, value)) / 100) * Math.PI * 2;
    return {
      track: roughLoop(ellipseOutline(c, c, r, r), { seed, jitter: 0.6, overshoot: 0.04, drift: 0.8 }),
      arc: value > 0 ? [roughArc(c, c, r, [a0, a1], { seed: seed + 1, jitter: 0.7 }), roughArc(c, c, r - 1, [a0 + 0.05, a1 - 0.05], { seed: seed + 2, jitter: 1 })] : [],
    };
  }, [size, value, seed]);

  return (
    <Box role="img" aria-label={label} style={{ position: 'relative', width: size, height: size, flexShrink: 0 }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} style={{ position: 'absolute', inset: 0, overflow: 'visible' }} aria-hidden>
        <Strokes frames={[[paths.track]]} look={{ color: 'var(--monty-pencil)', width: 1.1, opacity: 0.35 }} motion="none" />
        {paths.arc.length > 0 && (
          <>
            <Strokes frames={[[paths.arc[0]]]} look={{ color, width: 5, opacity: 0.85 }} motion="draw" delay={0.1} />
            <Strokes frames={[[paths.arc[1]]]} look={{ color, width: 2 }} motion="draw" delay={0.35} />
          </>
        )}
      </svg>
      <Box style={{ position: 'absolute', inset: 0, display: 'grid', placeItems: 'center' }}>{children}</Box>
    </Box>
  );
}
