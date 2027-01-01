import { useEffect, useMemo, useState } from 'react';
import { Alert, Button, Drawer, FileButton, Group, Loader, SegmentedControl, Select, Stack, Text } from '@mantine/core';
import { IconAlertCircle, IconFileTypePdf } from '@tabler/icons-react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import axios from 'axios';
import dayjs from 'dayjs';
import { haptic } from '../../lib/telegram';
import { statementsApi } from '../../services/finance';
import type { Category, StatementBank } from '../../types';
import { AmountText, pluralRu, useSnackbar } from '../../ui';
import { financeKeys, invalidateMoneyQueries, useCategories } from '../finance/queries';
import { ReviewDeck } from './ReviewDeck';
import { clearDraft, loadDraft, markOpened, saveDraft } from './draft';
import { ShareField } from './ShareField';
import { applyDraft, cardsToReview, countedTenge, decide, fullTenge, resumeCards, sections, toImport, toRows, type Decision, type ReviewCard, type ReviewRow } from './review';

const SKIP = 'skip';
const BANKS: { value: StatementBank; label: string }[] = [
  { value: 'kaspi', label: 'Kaspi Gold' },
  { value: 'freedom', label: 'Freedom' },
];
const day = (value: string) => dayjs(value).format('DD.MM');

function errorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (!error.response) return 'Нет связи с сервером. Проверьте интернет.';
  }
  return fallback;
}

/** Bank PDF → check the list → save. With `telegramFileId` the PDF is the one shared to the bot. */
export function StatementSheet({ onClose, telegramFileId }: { onClose: () => void; telegramFileId?: string }) {
  const queryClient = useQueryClient();
  const categories = useCategories();
  const snack = useSnackbar();
  const [bank, setBank] = useState<StatementBank>('kaspi');
  const [rows, setRows] = useState<ReviewRow[]>([]);
  const [deck, setDeck] = useState<{ cards: ReviewCard[]; start: number }>({ cards: [], start: 0 });
  const [deckDone, setDeckDone] = useState(false);
  const refreshPending = () => queryClient.invalidateQueries({ queryKey: financeKeys.pendingStatements() });

  const parse = useMutation({
    mutationFn: statementsApi.parse,
    onSuccess: data => {
      const fresh = toRows(data.items);
      const draft = telegramFileId ? loadDraft(telegramFileId) : {};
      const resumed = resumeCards(cardsToReview(fresh), draft);
      setRows(applyDraft(fresh, draft));
      setDeck({ cards: resumed.cards, start: Math.max(0, resumed.start) });
      setDeckDone(resumed.start === -1);
      haptic('success');
      if (data.items.length === 0) void refreshPending();
    },
    onError: () => haptic('error'),
  });
  const { mutate: parseSource } = parse;
  useEffect(() => {
    if (!telegramFileId) return;
    markOpened(telegramFileId);
    parseSource({ telegramFileId });
  }, [telegramFileId, parseSource]);
  const statement = parse.data;
  const { cards } = deck;
  const inDeck = cards.length > 0 && !deckDone;

  const save = useMutation({
    mutationFn: statementsApi.import,
    onSuccess: async result => {
      haptic('success');
      snack(`Записано: ${result.saved}, не учтено: ${result.skipped}`);
      if (telegramFileId) clearDraft();
      onClose();
      await Promise.all([refreshPending(), invalidateMoneyQueries(queryClient)]);
    },
    onError: error => {
      haptic('error');
      // Refused by the server (say, a deleted category): saved choices would be refused again.
      if (axios.isAxiosError(error) && error.response) clearDraft();
    },
  });

  const forget = useMutation({
    mutationFn: statementsApi.forgetPending,
    onSuccess: async () => { clearDraft(); onClose(); await refreshPending(); },
  });

  const apply = (keys: string[], decision: Decision) => {
    setRows(prev => decide(prev, keys, decision));
    if (telegramFileId) saveDraft(telegramFileId, keys, decision);
  };
  const onChange = (key: string, decision: Decision) => {
    if (decision.choice !== undefined) haptic('selection');
    apply([key], decision);
  };

  const left = rows.filter(r => r.choice === null).length;
  const recorded = rows.filter(r => typeof r.choice === 'number').length;
  const groups = sections(rows);
  const error = parse.isError ? errorMessage(parse.error, 'Не удалось прочитать выписку.')
    : save.isError ? errorMessage(save.error, 'Не удалось сохранить. Попробуйте ещё раз.') : null;

  const bankChoice = (
    <SegmentedControl fullWidth size="md" value={bank} data={BANKS}
      onChange={value => { haptic('selection'); parse.reset(); setBank(value as StatementBank); }} />
  );
  const picker = (label: string) => (
    <FileButton accept="application/pdf,.pdf" onChange={file => { if (file) { save.reset(); parse.mutate({ bank, file }); } }}>
      {props => <Button {...props} size="md" leftSection={<IconFileTypePdf size={18} />}>{label}</Button>}
    </FileButton>
  );

  return (
    <Drawer opened onClose={onClose} position="bottom" size="auto" radius="lg"
      title={<Text fw={700} size="lg">{rows.length > 0 ? (inDeck ? 'Что это было?' : 'Проверьте и запишите') : 'Загрузить выписку'}</Text>}
      styles={{
        content: { borderBottomLeftRadius: 0, borderBottomRightRadius: 0, maxHeight: '90dvh' },
        body: { paddingBottom: 'calc(16px + var(--monty-safe-bottom))' },
      }}>
      <Stack gap="md">
        {error && <Alert color="red" radius="lg" variant="light" icon={<IconAlertCircle size={18} />}>{error}</Alert>}

        {parse.isPending ? (
          <Stack align="center" py="xl" gap="sm"><Loader type="dots" /><Text c="dimmed">Читаю выписку…</Text></Stack>
        ) : !statement ? (
          <>
            {bankChoice}
            <Text size="sm" c="dimmed">
              Сохраните выписку по карте в приложении банка: PDF на русском, не скриншот. Загружайте свою выписку сами: операции запишутся на вас. Сам файл Монти не хранит.
            </Text>
            <Text size="sm" c="dimmed">
              Быстрее: в приложении банка нажмите «Поделиться» и отправьте PDF в чат с ботом Монти.
            </Text>
            {picker('Выбрать PDF')}
            {telegramFileId && parse.isError && (
              <Button variant="subtle" color="gray" loading={forget.isPending} onClick={() => forget.mutate(telegramFileId)}>
                Больше не открывать этот файл
              </Button>
            )}
          </>
        ) : rows.length === 0 ? (
          <>
            {bankChoice}
            <Text ta="center" py="md">
              {statement.already_imported > 0
                ? `Новых операций нет: всё по ${day(statement.covered_until)} уже загружено.`
                : `Новых операций нет. Монти берёт из выписок операции с ${day(statement.since)}.`}
            </Text>
            {picker('Выбрать другой файл')}
          </>
        ) : inDeck ? (
          <ReviewDeck cards={cards} rows={rows} categories={categories.data ?? []}
            start={deck.start} onDecide={apply} onDone={() => setDeckDone(true)} />
        ) : (
          <>
            <Text size="sm" c="dimmed">
              Новых: {rows.length}{statement.already_imported > 0 && ` · уже загружено: ${statement.already_imported}`} · выписка
              по {day(statement.covered_until)}
            </Text>
            <Stack gap="lg" style={{ overflowY: 'auto', maxHeight: '56dvh' }}>
              <Rows title="Вы разобрали" rows={groups.reviewed} categories={categories.data ?? []} onChange={onChange} />
              <Rows title="Как в прошлый раз" rows={groups.known} categories={categories.data ?? []} onChange={onChange} />
              <Rows title="Не учитываю" rows={groups.skipped} categories={categories.data ?? []} onChange={onChange} />
            </Stack>
            {cards.length > 0 && (
              <Button size="xs" variant="subtle" onClick={() => { setDeck({ cards, start: 0 }); setDeckDone(false); }}>Вернуться к карточкам</Button>
            )}
            <Button size="md" disabled={left > 0} loading={save.isPending}
              onClick={() => save.mutate(toImport(statement, rows))}>
              {left > 0 ? `Осталось выбрать: ${left}`
                : recorded > 0 ? `Записать ${recorded} ${pluralRu(recorded, ['операцию', 'операции', 'операций'])}`
                : 'Готово, записывать нечего'}
            </Button>
          </>
        )}
      </Stack>
    </Drawer>
  );
}

interface RowsProps {
  title: string;
  rows: ReviewRow[];
  categories: Category[];
  onChange: (key: string, decision: Decision) => void;
}

function Rows({ title, rows, categories, onChange }: RowsProps) {
  // Money in can only be income and money out only an expense, so each row offers one kind.
  const options = useMemo(() => {
    const of = (type: Category['type']) => [
      { value: SKIP, label: 'Не учитывать' },
      ...categories.filter(c => c.type === type).map(c => ({ value: String(c.id), label: `${c.icon} ${c.name}` })),
    ];
    return { in: of('INCOME'), out: of('EXPENSE') };
  }, [categories]);
  if (rows.length === 0) return null;

  return (
    <Stack gap={0}>
      <Text size="sm" fw={600} mb={4}>{title} · {rows.length}</Text>
      {rows.map(({ key, item, choice, comment, share }) => (
        <Stack key={key} gap={6} py={10} style={{ borderTop: '0.5px solid var(--monty-separator)' }}>
          <Group justify="space-between" wrap="nowrap" align="flex-start">
            <Stack gap={0} style={{ minWidth: 0 }}>
              <Text truncate>{comment || item.details || item.kind}</Text>
              <Text size="xs" c="dimmed">
                {[day(item.op_date), comment ? item.details : null, item.note ?? item.kind].filter(Boolean).join(' · ')}
              </Text>
            </Stack>
            <AmountText value={countedTenge({ key, item, choice, comment, share })}
              tone={item.amount > 0 ? 'income' : 'expense'} sign={item.amount > 0 ? 'always' : 'auto'} fw={600} />
          </Group>
          <Select aria-label={`Категория: ${item.details || item.kind}`} placeholder="Категория"
            data={item.amount > 0 ? options.in : options.out}
            value={choice === null ? null : String(choice)}
            onChange={value => { if (value) onChange(key, { choice: value === SKIP ? SKIP : Number(value) }); }}
            allowDeselect={false} radius="lg" comboboxProps={{ withinPortal: true, zIndex: 1000 }} />
          {item.amount < 0 && typeof choice === 'number' && (
            <ShareField full={fullTenge(item)} value={share} onChange={next => onChange(key, { share: next })} />
          )}
        </Stack>
      ))}
    </Stack>
  );
}
