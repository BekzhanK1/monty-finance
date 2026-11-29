import { Chip, Group, ScrollArea } from '@mantine/core';
import { categoryCounts, type CategoryFilter } from '../helpers';
import { CATEGORY_LABELS } from '../labels';
import type { WardrobeItem } from '../types';

interface CategoryChipsProps {
  items: WardrobeItem[];
  value: CategoryFilter;
  onChange: (value: CategoryFilter) => void;
}

export function CategoryChips({ items, value, onChange }: CategoryChipsProps) {
  const counts = categoryCounts(items);
  if (counts.length < 2) return null;
  return (
    <ScrollArea type="never" mt="sm">
      <Chip.Group value={value} onChange={v => onChange(v as CategoryFilter)}>
        <Group gap={6} wrap="nowrap">
          <Chip value="all" size="sm">Все · {items.length}</Chip>
          {counts.map(({ category, count }) => (
            <Chip key={category} value={category} size="sm">{CATEGORY_LABELS[category]} · {count}</Chip>
          ))}
        </Group>
      </Chip.Group>
    </ScrollArea>
  );
}
