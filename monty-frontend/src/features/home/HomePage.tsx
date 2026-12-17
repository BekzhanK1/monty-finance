import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ActionIcon,
  Box,
  Container,
  Group,
  SimpleGrid,
  Skeleton,
  Stack,
  Text,
  UnstyledButton,
} from '@mantine/core';
import {
  IconBasket,
  IconBook2,
  IconChevronRight,
  IconLayoutGrid,
  IconSettings,
  IconToolsKitchen2,
} from '@tabler/icons-react';
import { useAuth } from '../../hooks/useAuth';
import { Monty } from '../../brand/monty';
import { useCategories, useDashboard, useGoal, useTransactions } from '../finance/queries';
import { TransactionRow } from '../finance/TransactionRow';
import { AmountText, EmptyState, Section, SketchProgress, formatMoney, pluralRu } from '../../ui';
import { SERVICES, type ServiceDef } from '../services/catalog';
import { FEATURES } from '../../lib/features';
import { CatalogTile, ServiceTile } from '../services/ServiceTile';
import { ComingSoonSheet } from '../services/ComingSoonSheet';
import { WarehouseProvider } from '../food/WarehouseContext';
import { useToday } from '../food/queries';
import { useJournalOverview } from '../journal/queries';
import { streakLabel } from '../journal/mood';
import { computeHomeSummary } from './summary';
import { montySays } from './montyMood';
import { MoneyCard } from './components/MoneyCard';
import { QuickActions } from './components/QuickActions';

function greeting(now = new Date()): string {
  const h = now.getHours();
  if (h < 5) return 'Доброй ночи';
  if (h < 12) return 'Доброе утро';
  if (h < 18) return 'Добрый день';
  return 'Добрый вечер';
}

/** The superapp hub: money first, every other service one tap away, Monty keeping you company. */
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
  const [soon, setSoon] = useState<ServiceDef | null>(null);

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
        <ActionIcon variant="subtle" size="lg" radius="xl" aria-label="Настройки" onClick={() => navigate('/settings')}>
          <IconSettings size={22} stroke={1.6} />
        </ActionIcon>
      </Group>

      <Stack gap="lg" mt="sm">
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
          <MoneyCard summary={summary} says={says} />
        ) : (
          <Skeleton h={252} radius={22} />
        )}

        <QuickActions />

        <Section title="Сервисы" action={{ label: 'Все', onClick: () => navigate('/services') }} padded>
          <SimpleGrid cols={4} spacing={4} verticalSpacing="md">
            {SERVICES.slice(0, 7).map(s => <CatalogTile key={s.key} service={s} onSoon={setSoon} />)}
            <ServiceTile title="Все" icon={IconLayoutGrid} tint="var(--monty-hint)" onClick={() => navigate('/services')} />
          </SimpleGrid>
        </Section>

        {FEATURES.journal && <JournalWidget />}

        <WarehouseProvider>
          <KitchenWidget />
        </WarehouseProvider>

        {goal && goal.target_amount > 0 && goalPercent !== undefined && (
          <Section title="Цель" padded>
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
                {goal.daily_needed > 0 ? ` · откладывать ${formatMoney(goal.daily_needed)} в день` : ''}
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

      <ComingSoonSheet service={soon} onClose={() => setSoon(null)} />
    </Container>
  );
}

/** Today in the kitchen, at a glance. Hidden until Food has something to say. */
function KitchenWidget() {
  const navigate = useNavigate();
  const { data } = useToday();
  if (!data) return null;

  const planned = data.slots.length;
  const cooked = data.slots.filter(s => s.cooked_at).length;
  const next = data.slots.find(s => !s.cooked_at);
  const facts = [
    data.shopping_open > 0 && `${data.shopping_open} ${pluralRu(data.shopping_open, ['покупка', 'покупки', 'покупок'])} в списке`,
    data.expiring.length > 0 && `${data.expiring.length} скоро испортится`,
  ].filter(Boolean) as string[];
  if (planned === 0 && facts.length === 0) return null;

  return (
    <Section title="Кухня сегодня">
      <UnstyledButton
        onClick={() => navigate('/food')}
        className="monty-pressable"
        style={{ display: 'block', width: '100%' }}
      >
        <Group wrap="nowrap" gap={12} px={16} py={12}>
          <Box style={{ width: 40, height: 40, borderRadius: 12, display: 'grid', placeItems: 'center', background: 'color-mix(in srgb, var(--viz-2) 15%, var(--monty-surface))', color: 'var(--viz-2)', flexShrink: 0 }}>
            {planned > 0 ? <IconToolsKitchen2 size={22} /> : <IconBasket size={22} />}
          </Box>
          <Stack gap={0} style={{ flex: 1, minWidth: 0 }}>
            <Text fw={500} lineClamp={1}>
              {planned === 0
                ? 'Меню не запланировано'
                : next
                  ? `Дальше: ${next.dish_title ?? next.custom_title ?? 'блюдо'}`
                  : 'Всё приготовлено 🎉'}
            </Text>
            <Text size="xs" lineClamp={1} style={{ color: 'var(--monty-hint)' }}>
              {[planned > 0 && `${cooked} из ${planned} приготовлено`, ...facts].filter(Boolean).join(' · ')}
            </Text>
          </Stack>
          <IconChevronRight size={18} style={{ color: 'var(--monty-hint)', flexShrink: 0 }} />
        </Group>
      </UnstyledButton>
    </Section>
  );
}

/** Nudge towards today's journal entry and show the streak. */
function JournalWidget() {
  const navigate = useNavigate();
  const { data } = useJournalOverview();
  if (!data) return null;

  const { current, today_done } = data.me;
  const title = today_done ? 'Запись за сегодня есть' : 'Как прошёл день?';
  const subtitle = current > 0
    ? `Серия ${streakLabel(current)}${today_done ? '' : ' — не прерывайте её'}`
    : 'Пара строк — и день сохранён';

  return (
    <Section title="Дневник">
      <UnstyledButton
        onClick={() => navigate('/journal')}
        className="monty-pressable"
        style={{ display: 'block', width: '100%' }}
      >
        <Group wrap="nowrap" gap={12} px={16} py={12}>
          <Box style={{ width: 40, height: 40, borderRadius: 12, display: 'grid', placeItems: 'center', background: 'var(--monty-accent-soft)', color: 'var(--monty-accent)', flexShrink: 0 }}>
            <IconBook2 size={22} />
          </Box>
          <Stack gap={0} style={{ flex: 1, minWidth: 0 }}>
            <Text fw={500} lineClamp={1}>{title}</Text>
            <Text size="xs" lineClamp={1} style={{ color: 'var(--monty-hint)' }}>{subtitle}</Text>
          </Stack>
          {current > 0 && (
            <Text fw={700} fz={15} className="monty-tabular" style={{ color: 'var(--monty-accent)', flexShrink: 0 }}>🔥 {current}</Text>
          )}
          <IconChevronRight size={18} style={{ color: 'var(--monty-hint)', flexShrink: 0 }} />
        </Group>
      </UnstyledButton>
    </Section>
  );
}
