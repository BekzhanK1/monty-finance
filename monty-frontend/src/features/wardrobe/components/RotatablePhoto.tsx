import { ActionIcon, Box } from '@mantine/core';
import { IconRotateClockwise } from '@tabler/icons-react';
import { haptic } from '../../../lib/telegram';
import { useMutationFeedback } from '../../../ui';
import { useRotatePhoto } from '../queries';
import type { WardrobeItem } from '../types';
import { ItemPhoto } from './ItemPhoto';

/** Item photo with a "rotate 90°" button; each tap saves right away. Pass the live item. */
export function RotatablePhoto({ item, alt }: { item: WardrobeItem; alt: string }) {
  const rotate = useRotatePhoto();
  const handlers = useMutationFeedback(() => haptic('light'));

  return (
    <Box style={{ position: 'relative', width: 96, flexShrink: 0 }}>
      <ItemPhoto item={item} alt={alt} />
      <ActionIcon onClick={() => rotate.mutate(item.id, handlers('Не получилось повернуть фото'))}
        loading={rotate.isPending} aria-label="Повернуть фото" size="md" radius="xl" variant="filled"
        style={{ position: 'absolute', right: 4, bottom: 4 }}>
        <IconRotateClockwise size={16} />
      </ActionIcon>
    </Box>
  );
}
