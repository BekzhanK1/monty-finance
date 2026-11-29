import { Button, Container, Group, Skeleton, Text, TextInput } from '@mantine/core';
import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { haptic } from '../../lib/telegram';
import { EmptyState, PageHeader } from '../../ui';
import { CategoryChips } from './components/CategoryChips';
import { ItemGrid } from './components/ItemGrid';
import { OutfitCollage } from './components/OutfitCollage';
import { filterByCategory, MAX_OUTFIT_ITEMS, toggleId, type CategoryFilter } from './helpers';
import { useCreateOutfit, useDeleteOutfit, useItems, useOutfits, useUpdateOutfit } from './queries';
import type { Outfit, WardrobeItem } from './types';
import { useMutationFeedback } from './useMutationFeedback';

export function OutfitEditorPage() {
  const navigate = useNavigate();
  const { id } = useParams();
  const outfitId = id === undefined ? null : Number(id);
  const items = useItems();
  const outfits = useOutfits();
  const outfit = outfitId === null ? null : outfits.data?.find(o => o.id === outfitId);
  const back = () => navigate('/wardrobe/outfits');

  if (items.isError || outfits.isError) {
    return (
      <Shell title="Лук" onBack={back}>
        <EmptyState icon="⚠️" title="Не удалось загрузить"
          action={{ label: 'Повторить', onClick: () => { void items.refetch(); void outfits.refetch(); } }} />
      </Shell>
    );
  }
  if (items.isPending || outfits.isPending) return <Shell title="Лук" onBack={back}><Skeleton h={320} radius="lg" mt="md" /></Shell>;
  if (outfit === undefined) return <Shell title="Лук" onBack={back}><EmptyState icon="🔍" title="Лук не найден" /></Shell>;
  return <Editor key={outfit?.id ?? 'new'} outfit={outfit} items={items.data} onDone={back} />;
}

function Shell({ title, onBack, children }: { title: string; onBack: () => void; children: React.ReactNode }) {
  return (
    <Container size="sm" pb="var(--monty-page-pb)">
      <PageHeader title={title} onBack={onBack} />
      {children}
    </Container>
  );
}

function Editor({ outfit, items, onDone }: { outfit: Outfit | null; items: WardrobeItem[]; onDone: () => void }) {
  const [name, setName] = useState(outfit?.name ?? '');
  const [ids, setIds] = useState<number[]>(outfit?.items.map(i => i.id) ?? []);
  const [filter, setFilter] = useState<CategoryFilter>('all');
  const byId = new Map(items.map(i => [i.id, i]));
  const selected = ids.map(i => byId.get(i)).filter((i): i is WardrobeItem => i !== undefined);
  const { save, remove, saving, removing } = useEditorActions(outfit, onDone);
  const canSave = name.trim() !== '' && ids.length > 0;

  const toggle = (item: WardrobeItem) => {
    if (!ids.includes(item.id) && ids.length >= MAX_OUTFIT_ITEMS) return;
    haptic('selection');
    setIds(current => toggleId(current, item.id));
  };

  return (
    <Shell title={outfit ? 'Лук' : 'Новый лук'} onBack={onDone}>
      <Group align="flex-start" wrap="nowrap" mt="sm" gap="md">
        <div style={{ width: 112, flexShrink: 0 }}><OutfitCollage items={selected} /></div>
        <TextInput style={{ flex: 1 }} label="Название" placeholder="Например, офис по пятницам" maxLength={100}
          value={name} onChange={e => setName(e.currentTarget.value)} />
      </Group>
      <Text size="sm" mt="md" style={{ color: 'var(--monty-hint)' }}>
        Выбрано {ids.length} из {MAX_OUTFIT_ITEMS}. Нажмите на вещь, чтобы добавить или убрать.
      </Text>
      <CategoryChips items={items} value={filter} onChange={setFilter} />
      <div style={{ marginTop: 12 }}>
        <ItemGrid items={filterByCategory(items, filter)} selectedIds={ids} onSelect={toggle} />
      </div>
      <Group grow mt="lg">
        {outfit && <Button variant="light" color="red" size="md" loading={removing} onClick={remove}>Удалить</Button>}
        <Button size="md" disabled={!canSave} loading={saving}
          onClick={() => save({ name: name.trim(), item_ids: ids })}>Сохранить</Button>
      </Group>
    </Shell>
  );
}

function useEditorActions(outfit: Outfit | null, onDone: () => void) {
  const create = useCreateOutfit();
  const update = useUpdateOutfit();
  const del = useDeleteOutfit();
  const handlers = useMutationFeedback(onDone);
  return {
    saving: create.isPending || update.isPending,
    removing: del.isPending,
    save: (body: { name: string; item_ids: number[] }) => outfit
      ? update.mutate({ id: outfit.id, body }, handlers('Не получилось сохранить'))
      : create.mutate(body, handlers('Не получилось сохранить')),
    remove: () => outfit && del.mutate(outfit.id, handlers('Не получилось удалить')),
  };
}
