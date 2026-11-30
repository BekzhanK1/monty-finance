import { Button, Group, Loader, Text } from '@mantine/core';
import { IconScissors } from '@tabler/icons-react';
import { useMutationFeedback } from '../../../ui';
import { useSetCutout } from '../queries';
import type { WardrobeItem } from '../types';

const hint = { color: 'var(--monty-hint)' } as const;

/** Background removal status for one item, with the one action that makes sense in it. */
export function CutoutControl({ item }: { item: WardrobeItem }) {
  const setCutout = useSetCutout();
  const handlers = useMutationFeedback(() => undefined);
  const toggle = (enabled: boolean) => setCutout.mutate({ id: item.id, enabled }, handlers('Не получилось изменить фото'));

  if (item.cutout === 'pending') {
    return (
      <Group gap={8} wrap="nowrap">
        <Loader size="xs" />
        <Text size="sm" style={hint}>Вырезаю фон…</Text>
      </Group>
    );
  }
  if (item.cutout === 'done') {
    return (
      <Button variant="subtle" size="compact-sm" px={0} loading={setCutout.isPending} onClick={() => toggle(false)}>
        Вернуть оригинал
      </Button>
    );
  }
  return (
    <Group gap={6} wrap="nowrap">
      {item.cutout === 'failed' && <Text size="sm" style={hint}>Фон не вырезался.</Text>}
      <Button variant="subtle" size="compact-sm" px={0} leftSection={<IconScissors size={14} />}
        loading={setCutout.isPending} onClick={() => toggle(true)}>
        {item.cutout === 'failed' ? 'Ещё раз' : 'Вырезать фон'}
      </Button>
    </Group>
  );
}
