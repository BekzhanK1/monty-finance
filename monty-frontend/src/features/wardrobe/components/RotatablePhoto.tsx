import { ActionIcon, Box, UnstyledButton } from '@mantine/core';
import { IconRotateClockwise } from '@tabler/icons-react';
import { useState } from 'react';
import { haptic } from '../../../lib/telegram';
import { useMutationFeedback } from '../../../ui';
import { useRotatePhoto } from '../queries';
import type { WardrobeItem } from '../types';
import { ItemPhoto } from './ItemPhoto';
import { PhotoViewer } from './PhotoViewer';

/** Item photo: tap to view full screen, button to rotate 90° (saved right away). Pass the live item. */
export function RotatablePhoto({ item, alt }: { item: WardrobeItem; alt: string }) {
  const rotate = useRotatePhoto();
  const handlers = useMutationFeedback(() => haptic('light'));
  const [viewing, setViewing] = useState(false);

  return (
    <Box style={{ position: 'relative', width: 96, flexShrink: 0 }}>
      <UnstyledButton onClick={() => setViewing(true)} aria-label="Открыть фото на весь экран" style={{ display: 'block', width: '100%' }}>
        <ItemPhoto item={item} alt={alt} />
      </UnstyledButton>
      <ActionIcon onClick={() => rotate.mutate(item.id, handlers('Не получилось повернуть фото'))}
        loading={rotate.isPending} aria-label="Повернуть фото" size="md" radius="xl" variant="filled"
        style={{ position: 'absolute', right: 4, bottom: 4 }}>
        <IconRotateClockwise size={16} />
      </ActionIcon>
      {viewing && <PhotoViewer item={item} title={alt} onClose={() => setViewing(false)} />}
    </Box>
  );
}
