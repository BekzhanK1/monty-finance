import { Text, UnstyledButton } from '@mantine/core';
import dayjs from 'dayjs';
import { useNavigate } from 'react-router-dom';

/** Card spending is only known up to the last statement, so the "can spend" number needs its date. */
export function StatementFreshness({ until }: { until: string }) {
  const navigate = useNavigate();
  const days = dayjs().startOf('day').diff(dayjs(until), 'day');
  const stale = days >= 4; // longer than the gap between the Wednesday and Sunday reminders
  return (
    <UnstyledButton onClick={() => navigate('/settings')} px={4}>
      <Text size="xs" style={{ color: stale ? 'var(--monty-negative)' : 'var(--monty-hint)' }}>
        {`Траты по картам известны по ${dayjs(until).format('DD.MM')}`}{stale && ' · обновите выписку'}
      </Text>
    </UnstyledButton>
  );
}
