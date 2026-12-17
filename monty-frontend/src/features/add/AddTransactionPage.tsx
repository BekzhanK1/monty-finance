import { useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  ActionIcon,
  Alert,
  Box,
  Button,
  Container,
  Group,
  SegmentedControl,
  SimpleGrid,
  Skeleton,
  Stack,
  Text,
  TextInput,
} from '@mantine/core';
import { IconCheck, IconMicrophone } from '@tabler/icons-react';
import dayjs from 'dayjs';
import { haptic } from '../../lib/telegram';
import { useVoiceInput } from '../voice/VoiceContext';
import { useCategories, useCreateDeferred, useCreateTransaction, useTransactions } from '../finance/queries';
import type { Category } from '../../types';
import { PageHeader, SketchFrame, formatMoney } from '../../ui';
import { CategoryTile } from './components/CategoryTile';
import { DateChips } from './components/DateChips';
import { NumKey } from './components/NumKey';
import { applyKey, evaluateAmount, formatExpression, hasOperator, type NumpadKey } from './amountExpression';
import { rankCategories } from './rankCategories';

type TxType = 'EXPENSE' | 'INCOME';

const KEYS: NumpadKey[][] = [
  ['7', '8', '9', 'back'],
  ['4', '5', '6', '+'],
  ['1', '2', '3', '-'],
  ['000', '0', 'clear'],
];

const RECENT_SINCE = dayjs().subtract(90, 'day').format('YYYY-MM-DD');
const COLLAPSED_COUNT = 8;

export function AddTransactionPage() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const openVoice = useVoiceInput();
  const categoriesQuery = useCategories();
  const recentQuery = useTransactions({ start_date: RECENT_SINCE });
  // `?deferred=1` (from the hidden «Отложенные» screen): save as a hidden expense, no voice, no income.
  const deferred = params.get('deferred') === '1';
  const createTransaction = useCreateTransaction();
  const createDeferred = useCreateDeferred();
  const create = deferred ? createDeferred : createTransaction;

  const [type, setType] = useState<TxType>(!deferred && params.get('type') === 'INCOME' ? 'INCOME' : 'EXPENSE');
  const [expr, setExpr] = useState('');
  const [categoryId, setCategoryId] = useState<number | null>(null);
  const [comment, setComment] = useState('');
  const [date, setDate] = useState<string | null>(null); // null = today
  const [showAll, setShowAll] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const amount = evaluateAmount(expr);
  const today = dayjs().format('YYYY-MM-DD');
  const yesterday = dayjs().subtract(1, 'day').format('YYYY-MM-DD');

  const categories = useMemo(
    () => rankCategories((categoriesQuery.data ?? []).filter(c => c.type === type), recentQuery.data ?? []),
    [categoriesQuery.data, recentQuery.data, type],
  );
  const visible = showAll ? categories : categories.slice(0, COLLAPSED_COUNT);
  const selected = categories.find(c => c.id === categoryId) ?? null;
  // Keep a selection made from the expanded list visible after collapsing.
  const shown = selected && !visible.includes(selected) ? [...visible.slice(0, COLLAPSED_COUNT - 1), selected] : visible;

  const canSave = amount !== null && amount > 0 && selected !== null;

  const press = (key: NumpadKey) => {
    haptic(key === 'clear' ? 'medium' : 'light');
    setExpr(prev => applyKey(prev, key));
  };

  const pickCategory = (category: Category) => {
    haptic('selection');
    setCategoryId(category.id);
  };

  const save = async () => {
    if (!canSave || amount === null || !selected) return;
    setError(null);
    try {
      await create.mutateAsync({
        category_id: selected.id,
        amount,
        comment: comment.trim() || undefined,
        transaction_date: date,
      });
      haptic('success');
      navigate(deferred ? '/deferred' : '/', { replace: true });
    } catch {
      haptic('error');
      setError('Не удалось сохранить. Проверьте соединение и попробуйте ещё раз.');
    }
  };

  const goBack = () => navigate(-1);

  return (
    <Box style={{ minHeight: '100dvh', display: 'flex', flexDirection: 'column', background: 'var(--monty-bg)' }}>
      <Container size="xs" w="100%" style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        <PageHeader
          title={deferred ? 'Отложенный расход' : 'Новая операция'}
          onBack={goBack}
          right={!deferred && (
            <ActionIcon
              variant="light"
              size="lg"
              radius="xl"
              aria-label="Голосом"
              onClick={() => {
                haptic('medium');
                openVoice({ onSaved: () => navigate('/', { replace: true }) });
              }}
            >
              <IconMicrophone size={20} />
            </ActionIcon>
          )}
        />

        {!deferred && <SegmentedControl
          mt="sm"
          fullWidth
          value={type}
          onChange={value => {
            haptic('selection');
            setType(value as TxType);
            setCategoryId(null);
            setShowAll(false);
          }}
          data={[
            { value: 'EXPENSE', label: 'Расход' },
            { value: 'INCOME', label: 'Доход' },
          ]}
        />}

        {/* Amount */}
        <Stack gap={0} align="center" py="md" mih={92} justify="center" aria-live="polite">
          <Text size="sm" h={20} className="monty-tabular" style={{ color: 'var(--monty-hint)' }}>
            {hasOperator(expr) ? formatExpression(expr) : ''}
          </Text>
          <Text
            fz={44}
            fw={800}
            lh={1.1}
            className="monty-tabular"
            style={{
              letterSpacing: -0.5,
              color: amount ? (type === 'INCOME' ? 'var(--monty-income)' : 'var(--monty-text)') : 'var(--monty-hint)',
            }}
          >
            {formatMoney(amount ?? 0)}
          </Text>
        </Stack>

        {/* Categories */}
        {categoriesQuery.isPending ? (
          <SimpleGrid cols={4} spacing={8}>
            {Array.from({ length: 8 }).map((_, i) => <Skeleton key={i} h={68} radius="md" />)}
          </SimpleGrid>
        ) : (
          <>
            <SimpleGrid cols={4} spacing={8}>
              {shown.map(c => (
                <CategoryTile key={c.id} category={c} active={c.id === categoryId} onPick={pickCategory} />
              ))}
            </SimpleGrid>
            {categories.length > COLLAPSED_COUNT && (
              <Button variant="subtle" size="xs" mt={4} onClick={() => setShowAll(v => !v)}>
                {showAll ? 'Свернуть' : `Все категории (${categories.length})`}
              </Button>
            )}
            {categories.length === 0 && (
              <Text size="sm" ta="center" py="sm" style={{ color: 'var(--monty-hint)' }}>
                Нет категорий {type === 'INCOME' ? 'доходов' : 'расходов'} — добавьте их в настройках.
              </Text>
            )}
          </>
        )}

        {/* Comment + date */}
        <Group gap={8} mt="sm" wrap="nowrap">
          <TextInput
            placeholder="Комментарий"
            aria-label="Комментарий"
            value={comment}
            onChange={e => setComment(e.currentTarget.value)}
            maxLength={255}
            style={{ flex: 1 }}
          />
          <DateChips date={date} today={today} yesterday={yesterday} onChange={setDate} />
        </Group>

        {error && <Alert mt="sm" color="red" variant="light">{error}</Alert>}

        <Box style={{ flex: 1 }} />
      </Container>

      {/* Numpad + save, pinned to the bottom */}
      <Box
        pt="sm"
        style={{
          position: 'sticky',
          bottom: 0,
          background: 'var(--monty-bg)',
          paddingBottom: 'calc(12px + var(--monty-safe-bottom))',
        }}
      >
        <Container size="xs">
          <SimpleGrid cols={4} spacing={6}>
            {KEYS.flat().map(key => (
              <NumKey key={key} k={key} onPress={press} />
            ))}
            <Box style={{ position: 'relative' }}>
              <Button
                h={52}
                w="100%"
                radius={12}
                disabled={!canSave}
                loading={create.isPending}
                onClick={save}
                aria-label="Сохранить"
              >
                <IconCheck size={26} stroke={2.4} />
              </Button>
              {canSave && <SketchFrame radius={12} seed={9} color="var(--monty-text)" opacity={0.7} outset={-1} />}
            </Box>
          </SimpleGrid>
        </Container>
      </Box>
    </Box>
  );
}
