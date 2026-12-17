import type { ReactNode } from 'react';
import { Box } from '@mantine/core';
import type { SketchMotion } from './motion';
import { SketchFrame } from './SketchFrame';

interface SketchCircleProps {
  children: ReactNode;
  color?: string;
  seed?: number;
  motion?: SketchMotion;
  strokeWidth?: number;
}

/** Circles a word or number by hand, like marking it on paper. */
export function SketchCircle({ children, color = 'var(--monty-accent)', seed = 1, motion = 'draw', strokeWidth = 1.7 }: SketchCircleProps) {
  return (
    <Box component="span" style={{ position: 'relative', display: 'inline-block', padding: '0 6px' }}>
      {children}
      <SketchFrame shape="ellipse" outset={4} color={color} seed={seed} motion={motion} strokeWidth={strokeWidth} opacity={1} />
    </Box>
  );
}
