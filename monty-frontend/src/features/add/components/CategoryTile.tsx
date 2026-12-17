import { Text, UnstyledButton } from '@mantine/core';
import type { Category } from '../../../types';
import { CategoryIcon, SketchFrame, groupTint } from '../../../ui';

interface CategoryTileProps {
  category: Category;
  active: boolean;
  onPick: (category: Category) => void;
}

/** A category to pick; the chosen one gets circled in pencil as you tap it. */
export function CategoryTile({ category, active, onPick }: CategoryTileProps) {
  return (
    <UnstyledButton
      onClick={() => onPick(category)}
      aria-pressed={active}
      className="monty-pressable"
      py={8}
      px={4}
      style={{
        position: 'relative',
        borderRadius: 14,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        gap: 4,
        background: active ? 'var(--monty-accent-soft)' : 'var(--monty-surface)',
      }}
    >
      {active && <SketchFrame radius={14} seed={category.id} color="var(--monty-accent)" strokeWidth={1.8} opacity={1} motion="draw" />}
      <CategoryIcon icon={category.icon} size={32} tint={groupTint(category.group)} />
      <Text fz={11} fw={active ? 600 : 500} ta="center" lineClamp={1} w="100%">{category.name}</Text>
    </UnstyledButton>
  );
}
