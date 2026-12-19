import { Box, Group, Text, UnstyledButton } from '@mantine/core';
import type { CSSProperties, ReactNode } from 'react';

interface SectionProps {
  title?: ReactNode;
  action?: { label: string; onClick: () => void };
  footer?: ReactNode;
  /** Render children without the surface card (for custom layouts). */
  bare?: boolean;
  padded?: boolean;
  children: ReactNode;
  style?: CSSProperties;
}

/** Grouped section: a serif heading, a paper card, an optional footer note. */
export function Section({ title, action, footer, bare = false, padded = false, children, style }: SectionProps) {
  return (
    <Box component="section" style={style}>
      {(title || action) && (
        <Group justify="space-between" px={4} mb={6} wrap="nowrap">
          {title ? (
            <Text component="h2" fz={17} fw={600} m={0} lh={1.3} style={{ color: 'var(--monty-section-header)', fontFamily: 'var(--monty-font-serif)' }}>
              {title}
            </Text>
          ) : <span />}
          {action && (
            <UnstyledButton onClick={action.onClick}
              // 44px tall tap target; the negative margin keeps the header row as it was.
              style={{ color: 'var(--monty-link)', fontSize: 14, fontWeight: 500, padding: '12px 8px', margin: '-12px -8px' }}>
              {action.label}
            </UnstyledButton>
          )}
        </Group>
      )}
      {bare ? children : (
        <Box
          style={{
            background: 'var(--monty-surface)',
            borderRadius: 'var(--monty-radius-card)',
            overflow: 'hidden',
            padding: padded ? 16 : undefined,
          }}
        >
          {children}
        </Box>
      )}
      {footer && (
        <Text size="xs" px={4} mt={6} style={{ color: 'var(--monty-hint)' }}>
          {footer}
        </Text>
      )}
    </Box>
  );
}
