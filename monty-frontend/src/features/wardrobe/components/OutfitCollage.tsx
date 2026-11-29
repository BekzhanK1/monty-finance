import { Box, SimpleGrid } from '@mantine/core';
import { itemTitle } from '../helpers';
import type { WardrobeItem } from '../types';
import { ItemPhoto } from './ItemPhoto';

const COLLAGE_SIZE = 4;

/** Up to four item photos in a 2×2 square. */
export function OutfitCollage({ items }: { items: WardrobeItem[] }) {
  const shown = items.slice(0, COLLAGE_SIZE);
  return (
    <Box style={{ aspectRatio: '1 / 1', borderRadius: 'var(--monty-radius-row)', overflow: 'hidden', background: 'var(--monty-surface-2)' }}>
      <SimpleGrid cols={shown.length === 1 ? 1 : 2} spacing={2} verticalSpacing={2}>
        {shown.map(item => <ItemPhoto key={item.id} itemId={item.id} alt={itemTitle(item)} radius={0} />)}
      </SimpleGrid>
    </Box>
  );
}
