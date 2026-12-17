import { Box, Group, UnstyledButton } from '@mantine/core';
import { IconCalendar } from '@tabler/icons-react';
import dayjs from 'dayjs';
import { SketchFrame } from '../../../ui';

/** Today / yesterday / any date; the chosen one is circled in pencil. */
export function DateChips({
  date,
  today,
  yesterday,
  onChange,
}: {
  date: string | null;
  today: string;
  yesterday: string;
  onChange: (date: string | null) => void;
}) {
  const custom = date !== null && date !== yesterday;
  const chip = (active: boolean) => ({
    position: 'relative' as const,
    height: 36,
    padding: '0 12px',
    borderRadius: 18,
    fontSize: 13,
    fontWeight: 600,
    whiteSpace: 'nowrap' as const,
    background: active ? 'var(--monty-accent-soft)' : 'var(--monty-surface)',
    color: 'var(--monty-text)',
  });
  const ring = (active: boolean, seed: number) =>
    active && <SketchFrame key={seed} radius={18} seed={seed} color="var(--monty-accent)" opacity={1} strokeWidth={1.6} motion="draw" passes={1} />;

  return (
    <Group gap={6} wrap="nowrap">
      <UnstyledButton style={chip(date === null)} onClick={() => onChange(null)} aria-pressed={date === null}>
        Сегодня{ring(date === null, 1)}
      </UnstyledButton>
      <UnstyledButton style={chip(date === yesterday)} onClick={() => onChange(yesterday)} aria-pressed={date === yesterday}>
        Вчера{ring(date === yesterday, 2)}
      </UnstyledButton>
      <Box component="label" style={{ ...chip(custom), display: 'grid', placeItems: 'center', cursor: 'pointer' }}>
        {ring(custom, 3)}
        {custom ? dayjs(date).format('D.MM') : <IconCalendar size={18} />}
        <input
          type="date"
          aria-label="Другая дата"
          max={today}
          value={date ?? today}
          onChange={e => onChange(!e.target.value || e.target.value === today ? null : e.target.value)}
          style={{ position: 'absolute', inset: 0, opacity: 0, width: '100%', cursor: 'pointer' }}
        />
      </Box>
    </Group>
  );
}
