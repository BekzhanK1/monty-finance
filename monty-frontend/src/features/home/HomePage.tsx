import { useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { Box, Container, Group, Skeleton, Stack, Text } from '@mantine/core';
import { useAuth } from '../../hooks/useAuth';
import { Monty } from '../../brand/monty';
import { useCategories, useDashboard, useGoal, useTransactions } from '../finance/queries';
import { TransactionRow } from '../finance/TransactionRow';
import { AmountText, EmptyState, Section, SketchProgress, formatMoney, pluralRu } from '../../ui';
import { computeHomeSummary } from './summary';
import { montySays } from './montyMood';
import { MoneyCard } from './components/MoneyCard';
import { QuickActions } from './components/QuickActions';
import { StatementInbox } from '../statement/StatementInbox';
import { StatementFreshness } from '../statement/StatementFreshness';
import { HelpButton } from '../help/HelpButton';

function greeting(now = new Date()): string {
  const h = now.getHours();
  if (h < 5) return 'Доброй ночи';
  if (h < 12) return 'Доброе утро';
  if (h < 18) return 'Добрый день';
  return 'Добрый вечер';
}

/** Home: this period's money at a glance, the goal and the latest operations, Monty keeping you company. */
export function HomePage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const dashboardQuery = useDashboard();
  const goalQuery = useGoal();
  const categoriesQuery = useCategories();
  const dashboard = dashboardQuery.data;
  const recentQuery = useTransactions(
    { start_date: dashboard?.period_start },
    { enabled: !!dashboard?.period_start },
  );

  const summary = useMemo(() => (dashboard ? computeHomeSummary(dashboard) : null), [dashboard]);
  const goal = goalQuery.data;
  const goalPercent = goal && goal.target_amount > 0
    ? Math.min(100, Math.max(0, goal.progress_percent ?? (goal.current_savings / goal.target_amount) * 100))
    : undefined;
  const says = useMemo(() => montySays(summary, { goalPercent }), [summary, goalPercent]);
  const categoriesById = useMemo(
    () => new Map((categoriesQuery.data ?? []).map(c => [c.id, c])),
    [categoriesQuery.data],
  );

  return (
    <Container size="sm" pb="var(--monty-page-pb)">
      <Group justify="space-between" wrap="nowrap" pt="md" pb={4}>
        <Group gap={10} wrap="nowrap" style={{ minWidth: 0 }}>
          <Monty head mood="idle" size={46} label={null} />
          <Stack gap={0} style={{ minWidth: 0 }}>
            <Text size="xs" style={{ color: 'var(--monty-hint)' }}>{greeting()}</Text>
            <Text fw={600} fz={20} lh={1.2} lineClamp={1} style={{ fontFamily: 'var(--monty-font-serif)' }}>{user?.first_name ?? 'Монти'}</Text>
          </Stack>
        </Group>
        <HelpButton topic="home" />
      </Group>

      <Stack gap="lg" mt="sm">
        <StatementInbox />
        {dashboardQuery.isError ? (
          <Box style={{ borderRadius: 'var(--monty-radius-card)', background: 'var(--monty-surface)' }}>
            <EmptyState
              icon={<Monty mood="worried" size={96} />}
              title="Не удалось загрузить бюджет"
              description="Проверьте соединение и попробуйте ещё раз."
              action={{ label: 'Повторить', onClick: () => void dashboardQuery.refetch() }}
            />
          </Box>
        ) : summary ? (
          <Stack gap={6}>
            <MoneyCard summary={summary} says={says} />
            {dashboard?.statements_until && <StatementFreshness until={dashboard.statements_until} />}
          </Stack>
        ) : (
          <Skeleton h={252} radius={22} />
        )}

        <QuickActions />

        {goal && goal.target_amount > 0 && goalPercent !== undefined && (
          <Section title="Цель" padded action={{ label: 'Изменить', onClick: () => navigate('/settings') }}>
            <Group justify="space-between" align="flex-end" mb={8} wrap="nowrap">
              <Stack gap={0}>
                <AmountText value={goal.current_savings} fz={22} fw={700} tone="savings" />
                <Text size="xs" style={{ color: 'var(--monty-hint)' }}>из {formatMoney(goal.target_amount)}</Text>
              </Stack>
              <Text fw={700} className="monty-tabular" style={{ color: 'var(--monty-savings)' }}>{goalPercent.toFixed(0)}%</Text>
            </Group>
            <SketchProgress value={goalPercent} color="var(--monty-savings)" seed={51} label={`Накоплено ${goalPercent.toFixed(0)}% цели`} />
            {goal.days_remaining > 0 && (
              <Text size="xs" mt={8} style={{ color: 'var(--monty-hint)' }}>
                {`${goal.days_remaining} ${pluralRu(goal.days_remaining, ['день', 'дня', 'дней'])} до цели`}
                {goal.monthly_needed > 0 ? ` · откладывать ${formatMoney(goal.monthly_needed)} в месяц` : ''}
              </Text>
            )}
          </Section>
        )}

        <Section title="Последние операции" action={{ label: 'Все', onClick: () => navigate('/transactions') }}>
          {recentQuery.isPending && dashboard?.period_start ? (
            <Stack p="md" gap="sm">
              {[0, 1, 2].map(i => <Skeleton key={i} h={36} radius="md" />)}
            </Stack>
          ) : (recentQuery.data ?? []).length === 0 ? (
            <EmptyState
              icon={<Monty mood="idle" size={88} />}
              title="Пока пусто"
              description="Добавьте первую трату — кнопкой ＋ или голосом."
            />
          ) : (
            (recentQuery.data ?? []).slice(0, 4).map((t, i) => (
              <TransactionRow
                key={t.id}
                transaction={t}
                category={categoriesById.get(t.category_id)}
                showDate
                divider={i > 0}
                onClick={() => navigate(`/transactions?focus=${t.id}`)}
              />
            ))
          )}
        </Section>
      </Stack>
    </Container>
  );
}
