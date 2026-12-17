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

/** Budget details: group rings, the overall budget and every category limit (tap to edit). */
export function BudgetsPage() {
  const navigate = useNavigate();
  const dashboardQuery = useDashboard();
  const settingsQuery = useSettings();
  const dashboard = dashboardQuery.data;
  const [editing, setEditing] = useState<BudgetWithSpent | null>(null);
  const summary = useMemo(() => (dashboard ? computeHomeSummary(dashboard) : null), [dashboard]);
  const totalBudget = parseInt(settingsQuery.data?.total_budget || '0', 10);
  const budgets = dashboard?.budgets ?? [];

  return (
    <Container size="sm" pb="var(--monty-page-pb)">
      <PageHeader title="Бюджеты" onBack={() => navigate('/')} />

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

          {totalBudget > 0 && (
            <Section title="Общий бюджет">
              <ListRow title="На период" trailing={<AmountText value={totalBudget} fw={600} />} />
              <ListRow divider title="Свободно после трат" trailing={<AmountText value={totalBudget - summary.spent} tone="auto" fw={600} />} />
              <ListRow divider title="Свободно после плана" trailing={<AmountText value={totalBudget - summary.limit} tone="auto" fw={600} />} />
            </Section>
          )}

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
      {summary.savings > 0 && (
        <Stack
          gap={0}
          p="sm"
          justify="center"
          style={{ position: 'relative', borderRadius: 'var(--monty-radius-card)', background: 'var(--monty-surface)' }}
        >
          <SketchFrame radius={18} seed={65} opacity={0.4} />
          <Text size="xs" style={{ color: 'var(--monty-hint)' }}>Отложено</Text>
          <AmountText value={summary.savings} tone="savings" fw={700} />
        </Stack>
      )}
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
  const percent = budget.limit_amount > 0 ? (budget.spent / budget.limit_amount) * 100 : 0;
  const over = !isSavings && budget.remaining < 0;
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
          {!isSavings && budget.limit_amount > 0 && (
            <>
              <SketchProgress
                value={percent}
                color={barColor(percent, over, tint)}
                seed={budget.category_id}
                label={`${budget.category_name}: потрачено ${Math.round(percent)}% лимита`}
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
  if (!over) return <AmountText value={budget.remaining} tone="auto" fw={600} />;
  return (
    <SketchCircle color="var(--monty-negative)" motion="boil" seed={budget.category_id}>
      <AmountText value={budget.remaining} tone="auto" fw={700} />
    </SketchCircle>
  );
}
