import { ActionIcon, Box } from '@mantine/core';
import { IconRotateClockwise } from '@tabler/icons-react';
import { useState } from 'react';
import { apiErrorMessage } from '../../../lib/apiError';
import { haptic } from '../../../lib/telegram';
import { useSnackbar } from '../../../ui';
import { useRotatePhoto } from '../queries';
import type { WardrobeItem } from '../types';
import { ItemPhoto } from './ItemPhoto';

/** Item photo with a "rotate 90°" button; each tap saves right away. */
export function RotatablePhoto({ item, alt }: { item: WardrobeItem; alt: string }) {
  // The sheet keeps the item it was opened with; track the photo version we last saved here.
  const [photo, setPhoto] = useState<Pick<WardrobeItem, 'id' | 'photo_version'>>(item);
  const rotate = useRotatePhoto();
  const snack = useSnackbar();

  const onRotate = () => rotate.mutate(photo, {
    onSuccess: updated => {
      haptic('light');
      setPhoto(updated);
    },
    onError: e => {
      haptic('error');
      snack(apiErrorMessage(e, 'Не получилось повернуть фото'), { duration: 6000 });
    },
  });

  return (
    <Box style={{ position: 'relative', width: 96, flexShrink: 0 }}>
      <ItemPhoto item={photo} alt={alt} />
      <ActionIcon onClick={onRotate} loading={rotate.isPending} aria-label="Повернуть фото"
        size="md" radius="xl" variant="filled"
        style={{ position: 'absolute', right: 4, bottom: 4 }}>
        <IconRotateClockwise size={16} />
      </ActionIcon>
    </Box>
  );
}
