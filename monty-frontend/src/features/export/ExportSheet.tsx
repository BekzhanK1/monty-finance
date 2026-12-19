import { Button, Drawer, Group, SegmentedControl, Stack, Text, TextInput } from '@mantine/core';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { getWebApp, haptic } from '../../lib/telegram';
import { transactionsApi } from '../../services/finance';
import { pluralRu, useSnackbar } from '../../ui';
import { useTrends } from '../analytics/queries';
import { financeKeys } from '../finance/queries';
import { copyText, exportRange, rowCount, type ExportChoice } from './exportRange';

const CHOICES: { value: ExportChoice; label: string }[] = [
  { value: 'current', label: 'Этот период' },
  { value: 'previous', label: 'Прошлый' },
  { value: 'all', label: 'Всё' },
  { value: 'custom', label: 'Даты' },
];

/**
 * Pick a range, then copy it as a table. The table is fetched as soon as the range is known, so the
 * copy happens right inside the tap: iOS drops clipboard access if a network request comes first.
 */
export function ExportSheet({ onClose, initialDays }: { onClose: () => void; initialDays?: { start: string; end: string } }) {
  const [choice, setChoice] = useState<ExportChoice>(initialDays ? 'custom' : 'current');
  const [custom, setCustom] = useState(initialDays ?? { start: '', end: '' });
  const periods = useTrends(2);
  const range = exportRange(choice, periods.data, custom);
  const table = useQuery({
    queryKey: [...financeKeys.transactions(), 'export', range],
    queryFn: () => transactionsApi.exportTable(range ?? {}),
    enabled: range !== null,
  });
  const snack = useSnackbar();
  const count = table.data === undefined ? null : rowCount(table.data);

  const copy = async () => {
    if (!table.data) return;
    const ok = await copyText(table.data);
    haptic(ok ? 'success' : 'error');
    snack(ok ? 'Скопировано: вставьте в Google Таблицы или Excel' : 'Не получилось скопировать');
    if (ok) onClose();
  };

  return (
    <Drawer opened onClose={onClose} position="bottom" size="auto" radius="lg"
      title={<Text fw={700} size="lg">Экспорт операций</Text>}
      styles={{ body: { paddingBottom: 'calc(16px + var(--monty-safe-bottom))' } }}>
      <Stack gap="md">
        <SegmentedControl fullWidth value={choice} data={CHOICES}
          onChange={v => { haptic('selection'); setChoice(v as ExportChoice); }} />
        {choice === 'custom' && (
          <Group grow>
            <TextInput label="С" type="date" size="md" value={custom.start}
              onChange={e => setCustom(c => ({ ...c, start: e.currentTarget.value }))} />
            <TextInput label="По" type="date" size="md" value={custom.end}
              onChange={e => setCustom(c => ({ ...c, end: e.currentTarget.value }))} />
          </Group>
        )}
        <Text size="sm" c="dimmed">
          {range === null ? (choice === 'custom' ? 'Выберите начало и конец' : 'Загружаю период…')
            : table.isError ? 'Не удалось загрузить операции'
            : count === null ? 'Считаю…'
            : count === 0 ? 'За этот период операций нет'
            : `${count} ${pluralRu(count, ['операция', 'операции', 'операций'])}. Копируется таблицей: колонки разложатся сами`}
        </Text>
        <Button size="md" disabled={!count} loading={range !== null && table.isFetching} onClick={() => void copy()}>
          Скопировать
        </Button>
        {/* Inside Telegram a downloaded file opens as text on screen, so the file button is for the browser only. */}
        {!getWebApp() && (
          <Button size="md" variant="light" disabled={!count} onClick={() => void transactionsApi.downloadCsv(range ?? {})}>
            Скачать .csv
          </Button>
        )}
      </Stack>
    </Drawer>
  );
}
