import { Container, Skeleton } from '@mantine/core';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { EmptyState, PageHeader } from '../../ui';
import { AddItemButton } from './components/AddItemButton';
import { CategoryChips } from './components/CategoryChips';
import { ItemGrid } from './components/ItemGrid';
import { ItemSheet } from './components/ItemSheet';
import { WardrobeTabs } from './components/WardrobeTabs';
import { filterByCategory, type CategoryFilter } from './helpers';
import { useItems } from './queries';
import type { WardrobeItem } from './types';

interface Editing {
  item: WardrobeItem;
  suggest: boolean;
}

export function WardrobePage() {
  const navigate = useNavigate();
  const { data: items = [], isPending, isError, refetch } = useItems();
  const [filter, setFilter] = useState<CategoryFilter>('all');
  const [editing, setEditing] = useState<Editing | null>(null);
  const visible = filterByCategory(items, filter);

  return (
    <Container size="sm" pb="var(--monty-page-pb)">
      <PageHeader title="Гардероб" onBack={() => navigate('/services')}
        right={<AddItemButton onCreated={item => setEditing({ item, suggest: true })} />} />
      <WardrobeTabs />
      <CategoryChips items={items} value={filter} onChange={setFilter} />
      <Body isError={isError} isPending={isPending} hasItems={items.length > 0} onRetry={() => void refetch()}>
        <ItemGrid items={visible} onSelect={item => setEditing({ item, suggest: false })} />
      </Body>
      {editing && (
        <ItemSheet key={editing.item.id} item={editing.item} suggest={editing.suggest} onClose={() => setEditing(null)} />
      )}
    </Container>
  );
}

interface BodyProps {
  isError: boolean;
  isPending: boolean;
  hasItems: boolean;
  onRetry: () => void;
  children: React.ReactNode;
}

function Body({ isError, isPending, hasItems, onRetry, children }: BodyProps) {
  if (isError) return <EmptyState icon="⚠️" title="Не удалось загрузить" action={{ label: 'Повторить', onClick: onRetry }} />;
  if (isPending) return <Skeleton h={260} radius="lg" mt="md" />;
  if (!hasItems) {
    return (
      <EmptyState icon="👕" title="Гардероб пуст"
        description="Сфотографируйте вещь на ровном фоне — ИИ подскажет название, категорию и цвет." />
    );
  }
  return <div style={{ marginTop: 16 }}>{children}</div>;
}
