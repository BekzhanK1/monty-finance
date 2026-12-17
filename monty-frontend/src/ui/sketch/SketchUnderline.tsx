import { useMemo } from 'react';
import { Box } from '@mantine/core';
import { useElementSize } from '@mantine/hooks';
import { scribblePath } from './geometry';
import type { SketchMotion } from './motion';
import { Strokes } from './Strokes';

interface SketchUnderlineProps {
  /** Width in px; by default the underline fills its container. */
  width?: number;
  color?: string;
  strokeWidth?: number;
  seed?: number;
  motion?: Exclude<SketchMotion, 'boil'>;
  delay?: number;
}

const HEIGHT = 12;

/** A marker stroke under a heading or number, drawn on mount. */
export function SketchUnderline({ width, color = 'var(--monty-accent)', strokeWidth = 3, seed = 1, motion = 'draw', delay = 0.2 }: SketchUnderlineProps) {
  const { ref, width: measured } = useElementSize<HTMLDivElement>();
  const w = Math.round(width ?? measured);
  const d = useMemo(() => (w > 0 ? scribblePath(w, HEIGHT / 2 - 2, seed) : ''), [w, seed]);

  return (
    <Box ref={ref} aria-hidden style={{ width: width ?? '100%', height: HEIGHT, lineHeight: 0 }}>
      {d && (
        <svg width={w} height={HEIGHT} viewBox={`0 0 ${w} ${HEIGHT}`} style={{ overflow: 'visible' }}>
          <Strokes frames={[[d]]} look={{ color, width: strokeWidth }} motion={motion} delay={delay} />
        </svg>
      )}
    </Box>
  );
}
