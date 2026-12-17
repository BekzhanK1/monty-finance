import { useMemo } from 'react';
import { Box } from '@mantine/core';
import { useElementSize } from '@mantine/hooks';
import { roughLine } from './geometry';
import { Strokes } from './Strokes';

interface SketchProgressProps {
  /** 0–100; values past 100 draw a full bar. */
  value: number;
  color?: string;
  /** Where the value "should" be now, 0–100: a small pencil tick. */
  mark?: number;
  seed?: number;
  label: string;
}

const H = 14;
const MID = 7;

/** A progress bar drawn with a marker over a faint pencil track. */
export function SketchProgress({ value, color = 'var(--monty-accent)', mark, seed = 1, label }: SketchProgressProps) {
  const { ref, width } = useElementSize<HTMLDivElement>();
  const w = Math.round(width);
  const paths = useMemo(() => {
    if (w <= 0) return null;
    const x = (w * Math.max(0, Math.min(100, value))) / 100;
    const m = mark === undefined ? null : (w * Math.max(0, Math.min(100, mark))) / 100;
    return {
      track: roughLine([0, MID], [w, MID], { seed, jitter: 0.6 }),
      fill: x > 2 ? [roughLine([1, MID], [x, MID], { seed: seed + 1, jitter: 0.7 }), roughLine([2, MID + 1.5], [x - 2, MID - 1], { seed: seed + 2, jitter: 0.9 })] : [],
      mark: m === null ? null : roughLine([m - 1, 0], [m + 1, H], { seed: seed + 3, jitter: 0.4 }),
    };
  }, [w, value, mark, seed]);
  const now = Math.round(Math.max(0, Math.min(100, value)));

  return (
    <Box ref={ref} role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={now} style={{ height: H, lineHeight: 0 }}>
      {paths && (
        <svg width={w} height={H} viewBox={`0 0 ${w} ${H}`} style={{ overflow: 'visible' }} aria-hidden>
          <Strokes frames={[[paths.track]]} look={{ color: 'var(--monty-pencil)', width: 1.2, opacity: 0.35 }} motion="none" />
          {paths.fill.length > 0 && (
            <>
              <Strokes frames={[[paths.fill[0]]]} look={{ color, width: 5, opacity: 0.85 }} motion="draw" delay={0.1} />
              <Strokes frames={[[paths.fill[1]]]} look={{ color, width: 2.2 }} motion="draw" delay={0.35} />
            </>
          )}
          {paths.mark && <Strokes frames={[[paths.mark]]} look={{ color: 'var(--monty-pencil)', width: 1.6 }} motion="none" />}
        </svg>
      )}
    </Box>
  );
}
