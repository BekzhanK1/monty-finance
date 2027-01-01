import { useMemo, useRef, useState, type PointerEvent } from 'react';
import { ActionIcon, Box, Button, Group, Progress, SimpleGrid, Stack, Text, TextInput } from '@mantine/core';
import { useReducedMotion } from '@mantine/hooks';
import { IconArrowBackUp, IconCheck, IconX } from '@tabler/icons-react';
import dayjs from 'dayjs';
import { haptic } from '../../lib/telegram';
import type { Category } from '../../types';
import { AmountText, pluralRu } from '../../ui';
import { CategoryTile } from '../add/components/CategoryTile';
import { rankCategories } from '../add/rankCategories';
import { useTransactions } from '../finance/queries';
import { ShareField } from './ShareField';
import { countedTenge, fullTenge, splitCard, type Choice, type Decision, type ReviewCard, type ReviewRow } from './review';

const SWIPE_PX = 90;
const EXIT_MS = 180;
const COLLAPSED_COUNT = 8;
const day = (value: string) => dayjs(value).format('DD.MM');

interface ReviewDeckProps {
  cards: ReviewCard[];
  /** Index of the first card to show. */
  start?: number;
  /** Current choices: going back shows what was chosen. */
  rows: ReviewRow[];
  categories: Category[];
  onDecide: (keys: string[], decision: Decision) => void;
  onDone: () => void;
}

/** Right = count, left = do not count, a tap on a category = count as this one. */
export function ReviewDeck({ cards, start = 0, rows, categories, onDecide, onDone }: ReviewDeckProps) {
  const [deck, setDeck] = useState(cards);
  const [index, setIndex] = useState(start);
  const since = useMemo(() => dayjs().subtract(60, 'day').format('YYYY-MM-DD'), []);
  const recent = useTransactions({ start_date: since });
  const ranked = useMemo(() => rankCategories(categories, recent.data ?? []), [categories, recent.data]);
  const card = deck[index];
  const current = card.rows.map(row => rows.find(r => r.key === row.key) ?? row);

  const next = (decision: Decision) => {
    onDecide(card.rows.map(r => r.key), decision);
    if (index + 1 < deck.length) setIndex(index + 1);
    else onDone();
  };

  return (
    <Stack gap="sm">
      <Group gap="sm" wrap="nowrap">
        <ActionIcon variant="subtle" size="lg" radius="xl" aria-label="Назад" disabled={index === 0}
          onClick={() => { haptic('light'); setIndex(index - 1); }}>
          <IconArrowBackUp size={20} />
        </ActionIcon>
        <Progress value={(index / deck.length) * 100} style={{ flex: 1 }} aria-label="Разобрано" />
        <Text size="sm" c="dimmed" className="monty-tabular">{index + 1} из {deck.length}</Text>
      </Group>
      {/* A new key per card resets the drag, the name field and the expanded categories. */}
      <SwipeCard key={card.id} card={card} current={current} categories={ranked} onNext={next}
        onSplit={card.rows.length > 1
          ? () => setDeck([...deck.slice(0, index), ...splitCard(card), ...deck.slice(index + 1)])
          : undefined} />
    </Stack>
  );
}

interface SwipeCardProps {
  card: ReviewCard;
  /** The same rows with the choices made so far. */
  current: ReviewRow[];
  categories: Category[];
  onNext: (decision: Decision) => void;
  onSplit?: () => void;
}

function SwipeCard({ card, current, categories, onNext, onSplit }: SwipeCardProps) {
  const reducedMotion = useReducedMotion();
  const { item } = card.rows[0];
  const income = item.amount > 0;
  const single = card.rows.length === 1;
  const { choice: chosen } = current[0];
  const suggested = typeof chosen === 'number' ? chosen : item.category_id;

  const [comment, setComment] = useState(current[0].comment);
  const [share, setShare] = useState(current[0].share);
  const [showAll, setShowAll] = useState(false);
  const [needCategory, setNeedCategory] = useState(false);
  const [dx, setDx] = useState(0);
  const [dragging, setDragging] = useState(false);
  const start = useRef<{ x: number; y: number } | null>(null);
  const leaving = useRef(false);

  const options = useMemo(() => {
    const fitting = categories.filter(c => c.type === (income ? 'INCOME' : 'EXPENSE'));
    return [...fitting.filter(c => c.id === suggested), ...fitting.filter(c => c.id !== suggested)];
  }, [categories, income, suggested]);
  const suggestedCategory = options.find(c => c.id === suggested);

  const total = single ? countedTenge({ ...current[0], share }) : current.reduce((sum, r) => sum + countedTenge(r), 0);

  const leave = (choice: Choice) => {
    if (leaving.current) return; // a second tap during the exit must not answer the next card
    leaving.current = true;
    haptic(choice === 'skip' ? 'light' : 'medium');
    // One share cannot be split between several payments, so a group keeps what its rows had.
    const decision = single ? { choice, comment, share } : { choice, comment };
    if (reducedMotion) {
      onNext(decision);
      return;
    }
    setDx(choice === 'skip' ? -500 : 500);
    window.setTimeout(() => onNext(decision), EXIT_MS);
  };
  const accept = () => {
    if (suggestedCategory) {
      leave(suggestedCategory.id);
    } else {
      setDx(0);
      setNeedCategory(true);
      haptic('warning');
    }
  };

  const onPointerDown = (e: PointerEvent<HTMLDivElement>) => {
    if (leaving.current || (e.target as HTMLElement).closest('input')) return;
    start.current = { x: e.clientX, y: e.clientY };
  };
  const onPointerMove = (e: PointerEvent<HTMLDivElement>) => {
    if (!start.current || leaving.current) return;
    const moved = e.clientX - start.current.x;
    if (!dragging) {
      if (Math.abs(moved) < 10 || Math.abs(moved) < Math.abs(e.clientY - start.current.y)) return;
      // From here the card owns the pointer, so the category under the finger is not tapped.
      e.currentTarget.setPointerCapture(e.pointerId);
      setDragging(true);
    }
    setDx(moved);
  };
  const onPointerEnd = (e: PointerEvent<HTMLDivElement>) => {
    const swiped = dragging && start.current && e.type === 'pointerup' ? e.clientX - start.current.x : 0;
    start.current = null;
    setDragging(false);
    if (leaving.current) return;
    if (swiped > SWIPE_PX) accept();
    else if (swiped < -SWIPE_PX) leave('skip');
    else setDx(0);
  };

  const pull = Math.min(1, Math.abs(dx) / SWIPE_PX);
  return (
    <Stack gap="sm" style={{ overflowX: 'clip' }}>
      <Box onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={onPointerEnd} onPointerCancel={onPointerEnd}
        data-testid="swipe-card" p="md"
        style={{
          position: 'relative',
          borderRadius: 22,
          background: 'var(--monty-surface-2)',
          touchAction: 'pan-y', // vertical scrolling stays with the browser, horizontal is ours
          userSelect: 'none',
          transform: `translateX(${dx}px) rotate(${dx / 30}deg)`,
          transition: dragging || reducedMotion ? 'none' : `transform ${EXIT_MS}ms ease-out`,
        }}>
        {dx !== 0 && (
          <Text fw={700} px={10} py={4} aria-hidden style={{
            position: 'absolute', top: 12, zIndex: 1, borderRadius: 10, opacity: pull,
            [dx > 0 ? 'left' : 'right']: 12,
            background: 'var(--monty-surface)',
            border: '2px solid currentColor',
            color: dx > 0 ? 'var(--monty-income)' : 'var(--monty-negative)',
          }}>
            {dx > 0 ? (suggestedCategory ? `${suggestedCategory.icon} ${suggestedCategory.name}` : 'Выберите категорию') : 'Не учитывать'}
          </Text>
        )}

        <Stack gap="sm">
          <Stack gap={2} align="center">
            <Text size="sm" c="dimmed">{item.kind}</Text>
            <Text fw={600} fz={20} ta="center" lineClamp={2}>{item.details || 'Без названия'}</Text>
            <AmountText value={total} tone={income ? 'income' : 'expense'} sign={income ? 'always' : 'auto'} fz={30} fw={700} />
            <Text size="sm" c="dimmed" ta="center">
              {single ? day(item.op_date)
                : `${card.rows.length} ${pluralRu(card.rows.length, ['операция', 'операции', 'операций'])}: `
                  + card.rows.slice(0, 4).map(r => `${day(r.item.op_date)} ${fullTenge(r.item).toLocaleString('ru-RU')} ₸`).join(', ')
                  + (card.rows.length > 4 ? '…' : '')}
            </Text>
            {item.note && <Text size="sm" fw={600} ta="center" style={{ color: 'var(--monty-negative)' }}>{item.note}</Text>}
            {onSplit && <Button size="compact-xs" variant="subtle" onClick={onSplit}>За разное? Разобрать по одной</Button>}
          </Stack>

          <TextInput aria-label="Своё название" placeholder="Своё название, например «шаурма у дома»" radius="lg" maxLength={255}
            value={comment} onChange={e => setComment(e.currentTarget.value)} />
          {single && !income && <ShareField full={fullTenge(item)} value={share} onChange={setShare} />}

          <Text size="xs" ta="center" role={needCategory ? 'alert' : undefined}
            style={{ color: needCategory ? 'var(--monty-negative)' : 'var(--monty-hint)' }}>
            {needCategory ? 'Сначала нажмите на категорию' : 'Нажмите категорию, чтобы засчитать'}
          </Text>
          <SimpleGrid cols={4} spacing={6}>
            {(showAll ? options : options.slice(0, COLLAPSED_COUNT)).map(c => (
              <CategoryTile key={c.id} category={c} active={c.id === suggested} onPick={() => leave(c.id)} />
            ))}
          </SimpleGrid>
          {options.length > COLLAPSED_COUNT && (
            <Button variant="subtle" size="compact-xs" onClick={() => setShowAll(v => !v)}>
              {showAll ? 'Свернуть' : `Все категории (${options.length})`}
            </Button>
          )}
        </Stack>
      </Box>

      <Group grow>
        <Button size="md" px="xs" variant="default" leftSection={<IconX size={18} />} onClick={() => leave('skip')}>Не учитывать</Button>
        <Button size="md" px="xs" leftSection={<IconCheck size={18} />} onClick={accept}>Засчитать</Button>
      </Group>
    </Stack>
  );
}
