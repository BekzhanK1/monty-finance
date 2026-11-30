import { Button, Drawer, Group, NumberInput, SegmentedControl, Stack, Text, TextInput } from '@mantine/core';
import { useState } from 'react';
import { GROUP_LABEL, useMutationFeedback } from '../../../ui';
import { useDeleteCategory, useSaveCategory } from '../queries';
import { draftProblem, GROUP_ORDER } from '../settings';
import type { CategoryDraft, CategoryKind } from '../types';

const groupOptions = GROUP_ORDER.map(g => ({ value: g, label: GROUP_LABEL[g] }));
const kindOptions: { value: CategoryKind; label: string }[] = [
  { value: 'EXPENSE', label: 'Расход' },
  { value: 'INCOME', label: 'Доход' },
];

/** Create or edit a category with its monthly limit. Mount with a `key` per category. */
export function CategorySheet({ initial, onClose }: { initial: CategoryDraft; onClose: () => void }) {
  const [draft, setDraft] = useState(initial);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const save = useSaveCategory();
  const remove = useDeleteCategory();
  const handlers = useMutationFeedback(onClose);
  const edit = (patch: Partial<CategoryDraft>) => setDraft(d => ({ ...d, ...patch }));
  const problem = draftProblem(draft);

  const onDelete = () => {
    if (draft.id === null) return;
    if (!confirmDelete) {
      setConfirmDelete(true);
      return;
    }
    remove.mutate(draft.id, handlers('Не получилось удалить'));
  };

  return (
    <Drawer opened onClose={onClose} position="bottom" size="auto" radius="lg"
      title={<Text fw={700} size="lg">{draft.id === null ? 'Новая категория' : 'Категория'}</Text>}
      styles={{ body: { paddingBottom: 'calc(16px + var(--monty-safe-bottom))' } }}>
      <Stack gap="md">
        <Group align="flex-end" wrap="nowrap" gap="sm">
          <TextInput label="Эмодзи" size="md" w={76} maxLength={4} value={draft.icon}
            styles={{ input: { textAlign: 'center', fontSize: 22 } }}
            onChange={e => edit({ icon: e.currentTarget.value })} />
          <TextInput label="Название" size="md" style={{ flex: 1 }} maxLength={50} value={draft.name}
            onChange={e => edit({ name: e.currentTarget.value })} />
        </Group>
        <Stack gap={6}>
          <Text size="sm" fw={500}>Группа</Text>
          <SegmentedControl fullWidth data={groupOptions} value={draft.group}
            onChange={v => edit({ group: v as CategoryDraft['group'] })} />
        </Stack>
        <Stack gap={6}>
          <Text size="sm" fw={500}>Тип</Text>
          <SegmentedControl fullWidth data={kindOptions} value={draft.type}
            onChange={v => edit({ type: v as CategoryKind })} />
        </Stack>
        <NumberInput label="Лимит на месяц" description="0 — без лимита" size="md" value={draft.limit}
          allowDecimal={false} allowNegative={false} min={0} thousandSeparator=" " suffix=" ₸"
          onChange={v => edit({ limit: Number(v) || 0 })} />
        {confirmDelete && (
          <Text size="sm" style={{ color: 'var(--monty-destructive)' }}>
            Вместе с категорией удалятся все её траты. Нажмите «Удалить навсегда», чтобы подтвердить.
          </Text>
        )}
        <Group grow mt="xs">
          {draft.id !== null && (
            <Button variant="light" color="red" size="md" loading={remove.isPending} onClick={onDelete}>
              {confirmDelete ? 'Удалить навсегда' : 'Удалить'}
            </Button>
          )}
          <Button size="md" disabled={problem !== null} loading={save.isPending}
            onClick={() => save.mutate(draft, handlers('Не получилось сохранить категорию'))}>
            Сохранить
          </Button>
        </Group>
        {problem && draft.name !== '' && <Text size="sm" style={{ color: 'var(--monty-hint)' }}>{problem}</Text>}
      </Stack>
    </Drawer>
  );
}
