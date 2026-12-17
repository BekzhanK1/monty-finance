import { useNavigate } from 'react-router-dom';
import { Box, Group, Stack, Text, UnstyledButton } from '@mantine/core';
import { IconChevronRight } from '@tabler/icons-react';
import { haptic } from '../../../lib/telegram';
import { Monty } from '../../../brand/monty';
import { AmountText, SketchFrame, SketchProgress, SketchUnderline, formatMoney, pluralRu } from '../../../ui';
import type { HomeSummary } from '../summary';
import type { MontySays } from '../montyMood';

const shortDate = new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'short' });

interface Headline {
  label: string;
  amount: number;
  /** The amount is bad news (over budget or over today's limit). */
  alarm: boolean;
}

function headline(summary: HomeSummary): Headline {
  if (!summary.hasBudgets) return { label: 'Потрачено за период', amount: summary.spent, alarm: false };
  if (summary.remaining < 0) return { label: 'Бюджет превышен на', amount: -summary.remaining, alarm: true };
  if (summary.overToday > 0) return { label: 'Дневной лимит превышен на', amount: summary.overToday, alarm: true };
  return { label: 'Можно потратить сегодня', amount: summary.safePerDay, alarm: false };
}

function detailLine(summary: HomeSummary): string {
  if (!summary.hasBudgets) return 'Бюджеты не заданы';
  if (summary.remaining < 0) return `Потрачено ${formatMoney(summary.spent)} из ${formatMoney(summary.limit)}`;
  return `Осталось ${formatMoney(summary.remaining)} на ${summary.daysLeft} ${pluralRu(summary.daysLeft, ['день', 'дня', 'дней'])}`;
}

/** The hero on paper: today's money, underlined by hand, with Monty reacting in the corner. */
export function MoneyCard({ summary, says }: { summary: HomeSummary; says: MontySays }) {
  const navigate = useNavigate();
  const { label, amount, alarm } = headline(summary);

  return (
    <UnstyledButton
      onClick={() => {
        haptic('light');
        navigate('/budgets');
      }}
      className="monty-pressable"
      aria-label={`${label} ${formatMoney(amount)}. Открыть бюджеты`}
      style={{ display: 'block', position: 'relative', borderRadius: 22, padding: 18, background: 'var(--monty-surface)' }}
    >
      <SketchFrame radius={22} seed={3} opacity={0.5} />
      <Monty mood={says.mood} size={108} label={null} style={{ position: 'absolute', right: 0, top: -8 }} />

      <Stack gap={2} style={{ position: 'relative' }}>
        <Text size="sm" fw={500} pr={100} style={{ color: 'var(--monty-hint)' }}>{label}</Text>
        <Box style={{ display: 'inline-block', alignSelf: 'flex-start', maxWidth: 'calc(100% - 100px)' }}>
          <AmountText value={amount} sign="never" fz={38} fw={700} lh={1.15} style={{ letterSpacing: -0.5, color: alarm ? 'var(--monty-negative)' : 'var(--monty-text)' }} />
          <SketchUnderline color={alarm ? 'var(--monty-negative)' : 'var(--monty-accent)'} strokeWidth={3.4} seed={11} />
        </Box>
        <Text size="sm" mt={4} style={{ color: 'var(--monty-hint)' }}>{detailLine(summary)}</Text>
        {summary.hasBudgets && summary.remaining >= 0 && summary.spentToday > 0 && (
          <Text size="xs" style={{ color: 'var(--monty-hint)' }}>
            {`Сегодня ${formatMoney(summary.spentToday)} из ${formatMoney(summary.dailyLimit)}`}
          </Text>
        )}
      </Stack>

      {summary.hasBudgets && (
        <Box mt="md" style={{ position: 'relative' }}>
          <SketchProgress
            value={summary.spentPercent}
            mark={summary.timePercent}
            color={alarm ? 'var(--monty-negative)' : 'var(--monty-accent)'}
            seed={21}
            label={`Потрачено ${Math.round(summary.spentPercent)}% бюджета`}
          />
          <Group justify="space-between" mt={4}>
            <Text fz={11} style={{ color: 'var(--monty-hint)' }}>{`потрачено ${Math.round(summary.spentPercent)}%`}</Text>
            {summary.periodEnd && <Text fz={11} style={{ color: 'var(--monty-hint)' }}>{`до ${shortDate.format(summary.periodEnd)}`}</Text>}
          </Group>
        </Box>
      )}

      <Group mt="md" gap={10} wrap="nowrap" style={{ position: 'relative' }}>
        <Box px={12} py={9} style={{ position: 'relative', flex: 1, minWidth: 0 }}>
          <SketchFrame radius={12} seed={7} opacity={0.45} />
          <Text size="xs" fw={500} lh={1.35}>{says.text}</Text>
        </Box>
        <IconChevronRight size={18} style={{ color: 'var(--monty-hint)', flexShrink: 0 }} />
      </Group>
    </UnstyledButton>
  );
}
