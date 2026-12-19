import { Text } from '@mantine/core';
import type { Settings } from '../../../types';
import { formatMoney, ListRow, Section } from '../../../ui';
import { formatGoalDate, settingAmount, unallocated } from '../settings';
import type { SettingKey } from '../types';

const hint = { color: 'var(--monty-hint)' } as const;

interface BudgetSectionProps {
  settings: Settings;
  plannedSpending: number;
  plannedSavings: number;
  onEdit: (key: SettingKey) => void;
}

/** Income, salary day and how the plan uses the income — each editable row opens its own sheet. */
export function BudgetSection({ settings, plannedSpending, plannedSavings, onEdit }: BudgetSectionProps) {
  const income = settingAmount(settings.expected_income);
  const salaryDay = settingAmount(settings.salary_day);
  const free = unallocated(income, plannedSpending, plannedSavings);

  return (
    <Section title="Бюджет" footer="План трат — сумма лимитов «Базы» и «Комфорта». От него считается «Можно потратить сегодня».">
      <ListRow title="Ожидаемый доход" subtitle="Зарплаты за период" chevron onClick={() => onEdit('expected_income')}
        trailing={income > 0 ? <Text fw={600}>{formatMoney(income)}</Text> : <Text style={hint}>Не задан</Text>} />
      <ListRow divider title="День зарплаты" chevron onClick={() => onEdit('salary_day')}
        trailing={<Text fw={600}>{salaryDay > 0 ? `${salaryDay}-е число` : 'Не задан'}</Text>} />
      <ListRow divider title="План трат" trailing={<Text fw={600}>{formatMoney(plannedSpending)}</Text>} />
      {plannedSavings > 0 && (
        <ListRow divider title="План накоплений" trailing={<Text fw={600}>{formatMoney(plannedSavings)}</Text>} />
      )}
      {free !== null && (
        <ListRow divider title={free < 0 ? 'План больше дохода на' : 'Не распределено'}
          subtitle={free < 0 ? 'Уменьшите лимиты или план накоплений' : free > 0 ? 'Можно добавить в накопления' : undefined}
          trailing={<Text fw={600} style={{ color: free < 0 ? 'var(--monty-negative)' : undefined }}>{formatMoney(Math.abs(free))}</Text>} />
      )}
    </Section>
  );
}

/** The savings goal: amount and date. */
export function GoalSection({ settings, onEdit }: { settings: Settings; onEdit: (key: SettingKey) => void }) {
  const goal = settingAmount(settings.target_amount);
  const goalDate = formatGoalDate(settings.target_date);
  return (
    <Section title="Цель">
      <ListRow title="Сумма" chevron onClick={() => onEdit('target_amount')}
        trailing={goal > 0 ? <Text fw={600}>{formatMoney(goal)}</Text> : <Text style={hint}>Не задана</Text>} />
      <ListRow divider title="Дата" chevron onClick={() => onEdit('target_date')}
        trailing={<Text fw={goalDate ? 600 : undefined} style={goalDate ? undefined : hint}>{goalDate ?? 'Не задана'}</Text>} />
    </Section>
  );
}
