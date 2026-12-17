import { Box } from '@mantine/core';
import { SketchFrame, seedOf } from './sketch';

interface CategoryIconProps {
  icon: string;
  size?: number;
  /** CSS color used for the tinted circle behind the emoji. */
  tint?: string;
}

/** A category's emoji on a soft tinted disc, ringed in pencil a little off-register. */
export function CategoryIcon({ icon, size = 36, tint = 'var(--monty-accent)' }: CategoryIconProps) {
  return (
    <Box aria-hidden style={{ position: 'relative', width: size, height: size, flexShrink: 0 }}>
      <Box
        style={{
          position: 'absolute',
          inset: 1,
          transform: 'translate(1.5px, 1.5px)',
          borderRadius: '50%',
          background: `color-mix(in srgb, ${tint} 16%, transparent)`,
        }}
      />
      <SketchFrame
        shape="ellipse"
        size={{ width: size, height: size }}
        seed={seedOf(icon)}
        passes={1}
        strokeWidth={1.1}
        opacity={0.55}
      />
      <Box
        style={{
          position: 'absolute',
          inset: 0,
          display: 'grid',
          placeItems: 'center',
          fontSize: size * 0.5,
          lineHeight: 1,
        }}
      >
        {icon}
      </Box>
    </Box>
  );
}
