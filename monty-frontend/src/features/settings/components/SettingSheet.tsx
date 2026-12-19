import { Button, Drawer, NumberInput, Stack, Text, TextInput } from '@mantine/core';
import { useState } from 'react';
import { useMutationFeedback } from '../../../ui';
import { useUpdateSetting } from '../queries';
import { settingProblem } from '../settings';
import type { SettingKey } from '../types';

const FIELDS: Record<SettingKey, { title: string; label: string; hint?: string; kind: 'money' | 'day' | 'date' }> = {
  expected_income: {
    title: 'Ожидаемый доход', label: 'Сколько приходит за период', kind: 'money',
    hint: 'Все зарплаты пары от зарплаты до зарплаты. Нужен, чтобы видеть нераспределённые деньги',
  },
  salary_day: {
    title: 'День зарплаты', label: 'С этого числа начинается бюджетный период', kind: 'day',
    hint: 'Новый день действует со следующей зарплаты, прошлые периоды не меняются',
  },
  target_amount: { title: 'Сумма цели', label: 'Сколько хотите накопить', kind: 'money' },
  target_date: { title: 'Дата цели', label: 'К какому дню', kind: 'date' },
};

interface SettingSheetProps {
  field: SettingKey;
  initial: string;
  onClose: () => void;
}

/** Edits one setting and saves it on the button — never on every keystroke. Mount with `key={field}`. */
export function SettingSheet({ field, initial, onClose }: SettingSheetProps) {
  const [value, setValue] = useState(initial);
  const update = useUpdateSetting();
  const handlers = useMutationFeedback(onClose);
  const { title, label, hint, kind } = FIELDS[field];
  const problem = settingProblem(field, value);
  const numberValue = value === '' ? '' : Number(value);

  return (
    <Drawer opened onClose={onClose} position="bottom" size="auto" radius="lg"
      title={<Text fw={700} size="lg">{title}</Text>}
      styles={{ body: { paddingBottom: 'calc(16px + var(--monty-safe-bottom))' } }}>
      <Stack gap="md">
        {kind === 'date' ? (
          <TextInput label={label} type="date" size="md" value={value} onChange={e => setValue(e.currentTarget.value)} />
        ) : (
          <NumberInput label={label} description={hint} size="md" value={numberValue} allowDecimal={false} allowNegative={false}
            min={kind === 'day' ? 1 : 0} max={kind === 'day' ? 31 : undefined}
            thousandSeparator={kind === 'money' ? ' ' : undefined} suffix={kind === 'money' ? ' ₸' : undefined}
            onChange={v => setValue(String(v))} />
        )}
        {problem && value !== '' && <Text size="sm" style={{ color: 'var(--monty-destructive)' }}>{problem}</Text>}
        <Button size="md" disabled={problem !== null} loading={update.isPending}
          onClick={() => update.mutate({ key: field, value }, handlers('Не получилось сохранить'))}>
          Сохранить
        </Button>
      </Stack>
    </Drawer>
  );
}
