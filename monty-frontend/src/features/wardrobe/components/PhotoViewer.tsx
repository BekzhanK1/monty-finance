import { Center, Loader, Modal, Text } from '@mantine/core';
import { useItemPhoto } from '../queries';
import type { WardrobeItem } from '../types';

interface PhotoViewerProps {
  item: Pick<WardrobeItem, 'id' | 'photo_version'>;
  title: string;
  onClose: () => void;
}

/** The item's photo over the whole screen, fitted without cropping. */
export function PhotoViewer({ item, title, onClose }: PhotoViewerProps) {
  const { data: src, isPending, isError } = useItemPhoto(item.id, item.photo_version);
  return (
    <Modal opened onClose={onClose} fullScreen zIndex={1100} title={<Text fw={700}>{title}</Text>}
      styles={{
        content: { background: 'var(--monty-bg)' },
        header: { background: 'var(--monty-bg)' },
        body: { height: 'calc(100dvh - 60px)', padding: '0 0 var(--monty-safe-bottom)' },
      }}>
      <Center h="100%" onClick={onClose}>
        {isPending && <Loader type="dots" />}
        {isError && <Text style={{ color: 'var(--monty-hint)' }}>Фото не загрузилось</Text>}
        {src && <img src={src} alt={title} style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain' }} />}
      </Center>
    </Modal>
  );
}
