import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Box, Button, Container, Group, Skeleton, Stack, Text, UnstyledButton } from '@mantine/core';
import type { BudgetWithSpent } from '../../types';
import { haptic } from '../../lib/telegram';
import { useDashboard, useSettings } from './queries';
import {
  AmountText,
  CategoryIcon,
  EmptyState,
  ListRow,
  PageHeader,
  Section,
  SketchCircle,
  SketchFrame,
  SketchProgress,
  SketchRing,
  formatMoney,
  groupTint,
} from '../../ui';
import { BudgetSheet } from './components/BudgetSheet';
import { computeHomeSummary, type HomeSummary } from '../home/summary';
import { settingAmount, unallocated } from '../settings/settings';
import { HelpButton } from '../help/HelpButton';

/** Budget details: group rings, the overall budget and every category limit (tap to edit). */
export function BudgetsPage() {
  const navigate = useNavigate();
  const dashboardQuery = useDashboard();
  const settingsQuery = useSettings();
  const dashboard = dashboardQuery.data;
  const [editing, setEditing] = useState<BudgetWithSpent | null>(null);
  const summary = useMemo(() => (dashboard ? computeHomeSummary(dashboard) : null), [dashboard]);
  const income = settingAmount(settingsQuery.data?.expected_income);
  const budgets = dashboard?.budgets ?? [];
  const savingsPlan = budgets.filter(b => b.group === 'SAVINGS').reduce((s, b) => s + b.limit_amount, 0);

  return (
    <Container size="sm" pb="var(--monty-page-pb)">
      <PageHeader title="Бюджеты" onBack={() => navigate('/')} right={<HelpButton topic="budget" />} />

      {dashboardQuery.isError ? (
        <EmptyState
          icon="⚠️"
          title="Не удалось загрузить бюджет"
          action={{ label: 'Повторить', onClick: () => void dashboardQuery.refetch() }}
        />
      ) : !summary ? (
        <Stack gap="md" mt="sm">
          <Skeleton h={80} radius="lg" />
          <Skeleton h={220} radius="lg" />
        </Stack>
      ) : (
        <Stack gap="lg" mt="sm">
          {summary.hasBudgets ? (
            <GroupRings summary={summary} />
          ) : (
            <EmptyState
              icon="🗂️"
              title="Бюджетов пока нет"
              description="Задайте лимиты по категориям — и Монти посчитает, сколько можно тратить в день."
              action={{ label: 'Настроить', onClick: () => navigate('/settings') }}
            />
          )}

          <IncomePlan income={income} spendingPlan={summary.limit} savingsPlan={savingsPlan} onSetIncome={() => navigate('/settings')} />

          <BudgetGroupSection title="База" budgets={budgets.filter(b => b.group === 'BASE')} onSelect={setEditing} />
          <BudgetGroupSection title="Комфорт" budgets={budgets.filter(b => b.group === 'COMFORT')} onSelect={setEditing} />
          <BudgetGroupSection title="Накопления" budgets={budgets.filter(b => b.group === 'SAVINGS')} onSelect={setEditing} />

          <Button variant="light" onClick={() => navigate('/settings')}>Изменить категории и лимиты</Button>
        </Stack>
      )}

      <BudgetSheet budget={editing} onClose={() => setEditing(null)} />
    </Container>
  );
}

/** Where the expected income goes: spending plan, savings plan and what is left without a job. */
function IncomePlan({ income, spendingPlan, savingsPlan, onSetIncome }: {
  income: number; spendingPlan: number; savingsPlan: number; onSetIncome: () => void;
}) {
  const free = unallocated(income, spendingPlan, savingsPlan);
  if (free === null) {
    return (
      <Section title="Доход и план">
        <ListRow title="Укажите ожидаемый доход" subtitle="Тогда Монти покажет, сколько денег осталось без плана"
          chevron onClick={onSetIncome} />
      </Section>
    );
  }
  return (
    <Section title="Доход и план">
      <ListRow title="Ожидаемый доход" trailing={<AmountText value={income} fw={600} />} />
      <ListRow divider title="План трат" subtitle="База + Комфорт" trailing={<AmountText value={spendingPlan} fw={600} />} />
      {savingsPlan > 0 && <ListRow divider title="План накоплений" trailing={<AmountText value={savingsPlan} fw={600} />} />}
      <ListRow divider title={free < 0 ? 'План больше дохода на' : 'Не распределено'}
        trailing={<AmountText value={Math.abs(free)} fw={600} style={free < 0 ? { color: 'var(--monty-negative)' } : undefined} />} />
    </Section>
  );
}

function GroupRings({ summary }: { summary: HomeSummary }) {
  const rings = [
    { label: 'База', totals: summary.base, color: groupTint('BASE') },
    { label: 'Комфорт', totals: summary.comfort, color: groupTint('COMFORT') },
  ].filter(r => r.totals.limit > 0);

  return (
    <Group grow gap="sm" align="stretch">
      {rings.map((r, i) => {
        const over = r.totals.spent > r.totals.limit;
        return (
          <Group
            key={r.label}
            gap="sm"
            wrap="nowrap"
            p="sm"
            style={{ position: 'relative', borderRadius: 'var(--monty-radius-card)', background: 'var(--monty-surface)' }}
          >
            <SketchFrame radius={18} seed={60 + i} opacity={0.4} />
            <SketchRing
              size={56}
              value={r.totals.percent}
              color={over ? 'var(--monty-negative)' : r.color}
              seed={70 + i * 5}
              label={`${r.label}: потрачено ${Math.round(r.totals.percent)}%`}
            >
              <Text ta="center" fz={12} fw={700} className="monty-tabular">{Math.round(r.totals.percent)}%</Text>
            </SketchRing>
            <Stack gap={0} style={{ minWidth: 0 }}>
              <Text size="sm" fw={600}>{r.label}</Text>
              <Text size="xs" className="monty-tabular" style={{ color: over ? 'var(--monty-negative)' : 'var(--monty-hint)' }}>
                {over ? `−${formatMoney(r.totals.spent - r.totals.limit)}` : `${formatMoney(r.totals.limit - r.totals.spent)} ост.`}
              </Text>
            </Stack>
          </Group>
        );
      })}
    </Group>
  );
}

function BudgetGroupSection({ title, budgets, onSelect }: { title: string; budgets: BudgetWithSpent[]; onSelect: (b: BudgetWithSpent) => void }) {
  if (budgets.length === 0) return null;
  return (
    <Section title={title}>
      {budgets.map((b, i) => <BudgetRow key={b.category_id} budget={b} divider={i > 0} onClick={() => onSelect(b)} />)}
    </Section>
  );
}

function BudgetRow({ budget, divider, onClick }: { budget: BudgetWithSpent; divider: boolean; onClick: () => void }) {
  const isSavings = budget.group === 'SAVINGS';
  const hasLimit = budget.limit_amount > 0;
  const percent = hasLimit ? (budget.spent / budget.limit_amount) * 100 : 0;
  // A category without a limit cannot be "over"; its spending still counts against the plan.
  const over = !isSavings && hasLimit && budget.remaining < 0;
  const tint = groupTint(budget.group);

  return (
    <UnstyledButton
      onClick={() => {
        haptic('light');
        onClick();
      }}
      className="monty-pressable"
      style={{ display: 'block', width: '100%', position: 'relative' }}
    >
      {divider && (
        <Box aria-hidden style={{ position: 'absolute', top: 0, left: 64, right: 0, height: 1, transform: 'scaleY(0.5)', background: 'var(--monty-separator)' }} />
      )}
      <Group wrap="nowrap" gap={12} px={16} py={10}>
        <CategoryIcon icon={budget.category_icon} tint={tint} />
        <Stack gap={6} style={{ flex: 1, minWidth: 0 }}>
          <Group justify="space-between" wrap="nowrap" gap="xs">
            <Text fw={500} lineClamp={1}>{budget.category_name}</Text>
            <BudgetAmount budget={budget} over={over} />
          </Group>
          {!hasLimit && !isSavings && (
            <Text size="xs" style={{ color: 'var(--monty-hint)' }}>без лимита · входит в план трат</Text>
          )}
          {hasLimit && (
            <>
              <SketchProgress
                value={percent}
                color={isSavings ? tint : barColor(percent, over, tint)}
                seed={budget.category_id}
                label={`${budget.category_name}: ${isSavings ? 'отложено' : 'потрачено'} ${Math.round(percent)}% ${isSavings ? 'плана' : 'лимита'}`}
              />
              <Text size="xs" className="monty-tabular" style={{ color: 'var(--monty-hint)' }}>
                {formatMoney(budget.spent)} из {formatMoney(budget.limit_amount)}
              </Text>
            </>
          )}
        </Stack>
      </Group>
    </UnstyledButton>
  );
}

function barColor(percent: number, over: boolean, tint: string): string {
  if (over || percent >= 90) return 'var(--monty-negative)';
  if (percent >= 70) return 'var(--monty-warning)';
  return tint;
}

/** Remaining money; an overspent category is circled in red pencil that keeps trembling. */
function BudgetAmount({ budget, over }: { budget: BudgetWithSpent; over: boolean }) {
  if (budget.group === 'SAVINGS') return <AmountText value={budget.spent} tone="savings" fw={600} />;
  if (budget.limit_amount === 0) return <AmountText value={budget.spent} fw={600} />;
  if (!over) return <AmountText value={budget.remaining} tone="auto" fw={600} />;
  return (
    <SketchCircle color="var(--monty-negative)" motion="boil" seed={budget.category_id}>
      <AmountText value={budget.remaining} tone="auto" fw={700} />
    </SketchCircle>
  );
}
