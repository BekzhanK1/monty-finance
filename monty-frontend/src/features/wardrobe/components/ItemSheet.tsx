import { Button, Chip, Drawer, Group, Loader, Select, Stack, Text, TextInput } from '@mantine/core';
import { IconSparkles } from '@tabler/icons-react';
import { useState } from 'react';
import { apiErrorMessage } from '../../../lib/apiError';
import { blankToNull, itemTitle, mergeDraft } from '../helpers';
import { CATEGORIES, CATEGORY_LABELS, COLORS, COLOR_LABELS, SEASONS, SEASON_LABELS } from '../labels';
import { useDeleteItem, useLiveItem, useTagSuggestion, useUpdateItem } from '../queries';
import type { ItemCategory, ItemColor, ItemDraft, Season, WardrobeItem } from '../types';
import { useMutationFeedback } from '../../../ui';
import { CutoutControl } from './CutoutControl';
import { RotatablePhoto } from './RotatablePhoto';

interface ItemSheetProps {
  item: WardrobeItem;
  /** Ask the AI for tags (right after upload). */
  suggest: boolean;
  onClose: () => void;
}

const categoryOptions = CATEGORIES.map(c => ({ value: c, label: CATEGORY_LABELS[c] }));
const colorOptions = COLORS.map(c => ({ value: c, label: COLOR_LABELS[c] }));

/** Mount with `key={item.id}` so edits reset per item. */
export function ItemSheet({ item, suggest, onClose }: ItemSheetProps) {
  // Rotation and background removal change the photo while the sheet is open.
  const live = useLiveItem(item);
  const suggestion = useTagSuggestion(item.id, suggest);
  const [edits, setEdits] = useState<Partial<ItemDraft>>({});
  const draft = mergeDraft(item, suggestion.data, edits);
  const edit = (patch: Partial<ItemDraft>) => setEdits(e => ({ ...e, ...patch }));
  const update = useUpdateItem();
  const remove = useDeleteItem();
  const handlers = useMutationFeedback(onClose);

  return (
    <Drawer opened onClose={onClose} position="bottom" size="auto" radius="lg"
      title={<Text fw={700} size="lg">{itemTitle(draft)}</Text>}
      styles={{ body: { paddingBottom: 'calc(16px + var(--monty-safe-bottom))' } }}>
      <Stack gap="sm">
        <Group align="flex-start" wrap="nowrap" gap="md">
          <RotatablePhoto item={live} alt={itemTitle(draft)} />
          <Stack gap={6} style={{ minWidth: 0 }}>
            {suggest && <SuggestionStatus pending={suggestion.isPending} failed={suggestion.isError}
              error={suggestion.error} />}
            <CutoutControl item={live} />
          </Stack>
        </Group>
        <TextInput label="Название" placeholder="Например, белая рубашка" maxLength={100}
          value={draft.name ?? ''} onChange={e => edit({ name: blankToNull(e.currentTarget.value) })} />
        <Select label="Категория" data={categoryOptions} value={draft.category} allowDeselect={false}
          comboboxProps={{ withinPortal: true, zIndex: 1000 }}
          onChange={v => v && edit({ category: v as ItemCategory })} />
        <Select label="Цвет" data={colorOptions} value={draft.color} clearable placeholder="Не указан"
          comboboxProps={{ withinPortal: true, zIndex: 1000 }}
          onChange={v => edit({ color: v as ItemColor | null })} />
        <Stack gap={6}>
          <Text size="sm" fw={500}>Сезон</Text>
          <Chip.Group multiple value={draft.seasons} onChange={v => edit({ seasons: v as Season[] })}>
            <Group gap={6}>{SEASONS.map(s => <Chip key={s} value={s} size="sm">{SEASON_LABELS[s]}</Chip>)}</Group>
          </Chip.Group>
        </Stack>
        <TextInput label="Бренд" placeholder="Необязательно" maxLength={60}
          value={draft.brand ?? ''} onChange={e => edit({ brand: blankToNull(e.currentTarget.value) })} />
        <Group grow mt="xs">
          <Button variant="light" color="red" size="md" loading={remove.isPending}
            onClick={() => remove.mutate(item.id, handlers('Не получилось удалить'))}>Удалить</Button>
          <Button size="md" loading={update.isPending}
            onClick={() => update.mutate({ id: item.id, body: draft }, handlers('Не получилось сохранить'))}>
            Сохранить
          </Button>
        </Group>
      </Stack>
    </Drawer>
  );
}

function SuggestionStatus({ pending, failed, error }: { pending: boolean; failed: boolean; error: unknown }) {
  if (pending) {
    return (
      <Group gap={8} wrap="nowrap">
        <Loader size="xs" />
        <Text size="sm" style={{ color: 'var(--monty-hint)' }}>Распознаю вещь…</Text>
      </Group>
    );
  }
  if (failed) {
    return <Text size="sm" style={{ color: 'var(--monty-hint)' }}>{apiErrorMessage(error, 'Не получилось распознать. Заполните вручную.')}</Text>;
  }
  return (
    <Group gap={6} wrap="nowrap" style={{ color: 'var(--monty-hint)' }}>
      <IconSparkles size={16} />
      <Text size="sm">Проверьте поля и сохраните.</Text>
    </Group>
  );
}
