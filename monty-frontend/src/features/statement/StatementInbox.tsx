import { useState } from 'react';
import { Button, Group, Text } from '@mantine/core';
import dayjs from 'dayjs';
import { haptic } from '../../lib/telegram';
import { usePendingStatements } from '../finance/queries';
import { openedFiles } from './draft';
import { StatementSheet } from './StatementSheet';

const BANK_TITLES = { kaspi: 'Kaspi', freedom: 'Freedom' };

/** Statements shared to the bot open here by themselves on every launch until they are recorded. */
export function StatementInbox() {
  const waiting = usePendingStatements().data ?? [];
  // Files already shown during this launch: coming back to home must not open them again.
  const [seen, setSeen] = useState(openedFiles);
  const [chosen, setChosen] = useState<string | null>(null);
  const fileId = chosen ?? waiting.find(p => !seen.has(p.telegram_file_id))?.telegram_file_id;
  const close = () => {
    setChosen(null);
    setSeen(openedFiles());
  };
  if (waiting.length === 0) return null;

  return (
    <>
      {waiting.map(p => (
        <Group key={p.telegram_file_id} justify="space-between" wrap="nowrap" p="sm"
          style={{ borderRadius: 'var(--monty-radius-card)', background: 'var(--monty-accent-soft)' }}>
          <Text size="sm" fw={600}>
            {`Выписка ${BANK_TITLES[p.bank]} по ${dayjs(p.covered_until).format('DD.MM')} не разобрана`}
          </Text>
          <Button size="xs" style={{ flexShrink: 0 }} onClick={() => { haptic('light'); setChosen(p.telegram_file_id); }}>
            Разобрать
          </Button>
        </Group>
      ))}
      {fileId && <StatementSheet key={fileId} telegramFileId={fileId} onClose={close} />}
    </>
  );
}
