import './sketch.css';
import type { SketchMotion } from './motion';

export interface StrokeLook {
  /** CSS colour, normally a var(--monty-*) token. */
  color: string;
  width: number;
  opacity?: number;
}

interface StrokesProps {
  /** One frame per boil step; each frame is a list of passes (path `d` strings). */
  frames: string[][];
  look: StrokeLook;
  motion: SketchMotion;
  /** Seconds before the first pass starts drawing (motion="draw"). */
  delay?: number;
}

const PASS_GAP_S = 0.25;

/** The paths of one hand-drawn element, animated per `motion`. Render inside an <svg>. */
export function Strokes({ frames, look, motion, delay = 0 }: StrokesProps) {
  const paint = {
    fill: 'none',
    stroke: look.color,
    strokeWidth: look.width,
    strokeOpacity: look.opacity ?? 1,
    strokeLinecap: 'round' as const,
    strokeLinejoin: 'round' as const,
  };
  if (motion === 'boil') {
    return (
      <g className="monty-boil">
        {frames.map((frame, i) => (
          <g key={i}>{frame.map((d, j) => <path key={j} d={d} {...paint} />)}</g>
        ))}
      </g>
    );
  }
  const drawing = motion === 'draw';
  return (
    <g>
      {(frames[0] ?? []).map((d, j) => (
        <path
          key={j}
          d={d}
          {...paint}
          pathLength={drawing ? 1 : undefined}
          className={drawing ? 'monty-draw' : undefined}
          style={drawing ? { animationDelay: `${delay + j * PASS_GAP_S}s` } : undefined}
        />
      ))}
    </g>
  );
}

