import { ActionIcon, Container, SimpleGrid, Skeleton, Text, UnstyledButton } from '@mantine/core';
import { IconPlus } from '@tabler/icons-react';
import { useNavigate } from 'react-router-dom';
import { EmptyState, PageHeader, pluralRu } from '../../ui';
import { OutfitCollage } from './components/OutfitCollage';
import { WardrobeTabs } from './components/WardrobeTabs';
import { useItems, useOutfits } from './queries';
import type { Outfit } from './types';

export function OutfitsPage() {
  const navigate = useNavigate();
  const outfits = useOutfits();
  const items = useItems();
  const canCreate = (items.data?.length ?? 0) > 0;

  return (
    <Container size="sm" pb="var(--monty-page-pb)">
      <PageHeader title="Гардероб" onBack={() => navigate('/services')}
        right={canCreate && (
          <ActionIcon size="xl" radius="xl" variant="light" aria-label="Новый лук"
            onClick={() => navigate('/wardrobe/outfits/new')}>
            <IconPlus size={24} />
          </ActionIcon>
        )} />
      <WardrobeTabs />
      <OutfitsBody outfits={outfits.data ?? []} isPending={outfits.isPending} isError={outfits.isError}
        canCreate={canCreate} onRetry={() => void outfits.refetch()}
        onCreate={() => navigate(canCreate ? '/wardrobe/outfits/new' : '/wardrobe')}
        onOpen={id => navigate(`/wardrobe/outfits/${id}`)} />
    </Container>
  );
}

interface OutfitsBodyProps {
  outfits: Outfit[];
  isPending: boolean;
  isError: boolean;
  canCreate: boolean;
  onRetry: () => void;
  onCreate: () => void;
  onOpen: (id: number) => void;
}

function OutfitsBody({ outfits, isPending, isError, canCreate, onRetry, onCreate, onOpen }: OutfitsBodyProps) {
  if (isError) return <EmptyState icon="⚠️" title="Не удалось загрузить" action={{ label: 'Повторить', onClick: onRetry }} />;
  if (isPending) return <Skeleton h={260} radius="lg" mt="md" />;
  if (outfits.length === 0) {
    return (
      <EmptyState icon="✨" title="Луков пока нет"
        description={canCreate ? 'Соберите первый образ из своих вещей.' : 'Сначала добавьте вещи в гардероб.'}
        action={{ label: canCreate ? 'Собрать лук' : 'Добавить вещи', onClick: onCreate }} />
    );
  }
  return (
    <SimpleGrid cols={2} spacing={12} verticalSpacing={16} mt="md">
      {outfits.map(outfit => (
        <UnstyledButton key={outfit.id} className="monty-pressable" onClick={() => onOpen(outfit.id)}>
          <OutfitCollage items={outfit.items} />
          <Text fw={600} size="sm" mt={6} lineClamp={1}>{outfit.name}</Text>
          <Text size="xs" style={{ color: 'var(--monty-hint)' }}>
            {outfit.items.length} {pluralRu(outfit.items.length, ['вещь', 'вещи', 'вещей'])}
          </Text>
        </UnstyledButton>
      ))}
    </SimpleGrid>
  );
}
