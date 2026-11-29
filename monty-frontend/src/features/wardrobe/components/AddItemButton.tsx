import { ActionIcon, FileButton } from '@mantine/core';
import { IconCameraPlus } from '@tabler/icons-react';
import { useState } from 'react';
import { apiErrorMessage } from '../../../lib/apiError';
import { haptic } from '../../../lib/telegram';
import { useSnackbar } from '../../../ui';
import { prepareUpload } from '../image';
import { useCreateItem } from '../queries';
import type { WardrobeItem } from '../types';

/** Pick or shoot a photo, shrink it, upload it, then hand the new item to the editor. */
export function AddItemButton({ onCreated }: { onCreated: (item: WardrobeItem) => void }) {
  const create = useCreateItem();
  const snack = useSnackbar();
  const [preparing, setPreparing] = useState(false);

  const upload = async (file: File | null) => {
    if (!file) return;
    setPreparing(true);
    const photo = await prepareUpload(file);
    setPreparing(false);
    create.mutate(photo, {
      onSuccess: item => {
        haptic('success');
        onCreated(item);
      },
      onError: e => {
        haptic('error');
        snack(apiErrorMessage(e, 'Не получилось загрузить фото'), { duration: 6000 });
      },
    });
  };

  return (
    <FileButton onChange={upload} accept="image/jpeg,image/png,image/webp,image/*">
      {props => (
        <ActionIcon {...props} size="xl" radius="xl" variant="light" aria-label="Добавить вещь"
          loading={preparing || create.isPending}>
          <IconCameraPlus size={24} />
        </ActionIcon>
      )}
    </FileButton>
  );
}
