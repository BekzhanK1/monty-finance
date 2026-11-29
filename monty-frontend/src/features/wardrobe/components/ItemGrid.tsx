import { Box, SimpleGrid, Text, UnstyledButton } from '@mantine/core';
import { IconCheck } from '@tabler/icons-react';
import { itemTitle } from '../helpers';
import type { WardrobeItem } from '../types';
import { ItemPhoto } from './ItemPhoto';

interface ItemGridProps {
  items: WardrobeItem[];
  onSelect: (item: WardrobeItem) => void;
  /** When given, tiles show a selection mark (outfit builder). */
  selectedIds?: number[];
}

export function ItemGrid({ items, onSelect, selectedIds }: ItemGridProps) {
  return (
    <SimpleGrid cols={3} spacing={10} verticalSpacing={14}>
      {items.map(item => {
        const selected = selectedIds?.includes(item.id) ?? false;
        return (
          <UnstyledButton
            key={item.id}
            className="monty-pressable"
            onClick={() => onSelect(item)}
            aria-pressed={selectedIds ? selected : undefined}
            style={{ position: 'relative', minWidth: 0 }}
          >
            <Box style={{
              borderRadius: 'var(--monty-radius-row)',
              outline: selected ? '3px solid var(--monty-accent)' : 'none',
              outlineOffset: 2,
            }}>
              <ItemPhoto itemId={item.id} alt={itemTitle(item)} />
            </Box>
            {selected && <SelectedMark />}
            <Text size="xs" mt={4} lineClamp={1} style={{ color: 'var(--monty-subtitle)' }}>{itemTitle(item)}</Text>
          </UnstyledButton>
        );
      })}
    </SimpleGrid>
  );
}

function SelectedMark() {
  return (
    <Box style={{
      position: 'absolute', top: 6, right: 6, width: 22, height: 22, borderRadius: '50%',
      display: 'grid', placeItems: 'center',
      background: 'var(--monty-accent)', color: 'var(--monty-accent-text)',
    }}>
      <IconCheck size={14} stroke={3} />
    </Box>
  );
}
