import { Box, Skeleton } from '@mantine/core';
import { IconHanger, IconPhotoOff } from '@tabler/icons-react';
import { useItemPhoto } from '../queries';

interface ItemPhotoProps {
  itemId: number;
  alt: string;
  radius?: number | string;
}

/** Square photo tile; fetched with the auth token through the API client. */
export function ItemPhoto({ itemId, alt, radius = 'var(--monty-radius-row)' }: ItemPhotoProps) {
  const { data: src, isPending, isError } = useItemPhoto(itemId);
  const frame = { aspectRatio: '1 / 1', width: '100%', borderRadius: radius, overflow: 'hidden' } as const;

  if (isPending) return <Skeleton style={frame} />;
  if (isError || !src) {
    return (
      <Box style={{ ...frame, display: 'grid', placeItems: 'center', background: 'var(--monty-surface-2)', color: 'var(--monty-hint)' }}>
        {isError ? <IconPhotoOff size={28} aria-label="Фото не загрузилось" /> : <IconHanger size={28} />}
      </Box>
    );
  }
  return <img src={src} alt={alt} style={{ ...frame, objectFit: 'cover', display: 'block', background: 'var(--monty-surface-2)' }} />;
}
