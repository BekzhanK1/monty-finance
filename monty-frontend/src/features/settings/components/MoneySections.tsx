import { Text } from '@mantine/core';
import type { Settings } from '../../../types';
import { formatMoney, ListRow, Section } from '../../../ui';
import { formatGoalDate, settingAmount } from '../settings';
import type { SettingKey } from '../types';

interface MoneySectionsProps {
  settings: Settings;
  plannedSpending: number;
  onEdit: (key: SettingKey) => void;
}

const hint = { color: 'var(--monty-hint)' } as const;

/** Family budget, salary day and the savings goal — each row opens its own editor. */
export function MoneySections({ settings, plannedSpending, onEdit }: MoneySectionsProps) {
  const total = settingAmount(settings.total_budget);
  const goal = settingAmount(settings.target_amount);
  const goalDate = formatGoalDate(settings.target_date);
  const salaryDay = settingAmount(settings.salary_day);

  return (
    <>
      <Section title="Бюджет" footer="Лимиты категорий из групп «База» и «Комфорт» складываются в план трат.">
        <ListRow title="Семейный бюджет" subtitle="На месяц" chevron onClick={() => onEdit('total_budget')}
          trailing={<Text fw={600}>{formatMoney(total)}</Text>} />
        <ListRow divider title="День зарплаты" chevron onClick={() => onEdit('salary_day')}
          trailing={<Text fw={600}>{salaryDay > 0 ? `${salaryDay}-е число` : 'Не задан'}</Text>} />
        <ListRow divider title="План трат по категориям"
          trailing={<Text fw={600} style={plannedSpending > total && total > 0 ? { color: 'var(--monty-negative)' } : undefined}>
            {formatMoney(plannedSpending)}
          </Text>} />
      </Section>
      <Section title="Цель">
        <ListRow title="Сумма" chevron onClick={() => onEdit('target_amount')}
          trailing={goal > 0 ? <Text fw={600}>{formatMoney(goal)}</Text> : <Text style={hint}>Не задана</Text>} />
        <ListRow divider title="Дата" chevron onClick={() => onEdit('target_date')}
          trailing={<Text fw={goalDate ? 600 : undefined} style={goalDate ? undefined : hint}>{goalDate ?? 'Не задана'}</Text>} />
      </Section>
    </>
  );
}
