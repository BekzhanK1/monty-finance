import { Button, Code, Drawer, Group, Stack, Text } from '@mantine/core';
import { haptic } from '../../lib/telegram';
import { useMutationFeedback, useSnackbar } from '../../ui';
import { copyText } from '../export/exportRange';
import { useConnectorStatus, useDisconnectClaude, useLinkCode } from './queries';

/** Connect Claude (claude.ai or the app) to Monty as a read-only MCP connector. */
export function ClaudeSheet({ onClose }: { onClose: () => void }) {
  const status = useConnectorStatus();
  const link = useLinkCode();
  const disconnect = useDisconnectClaude();
  const handlers = useMutationFeedback(() => undefined);
  const snack = useSnackbar();
  const connected = status.data?.connected_clients ?? 0;
  const expires = link.data ? new Date(link.data.expires_at) : null;

  const copy = async (text: string, what: string) => {
    const ok = await copyText(text);
    haptic(ok ? 'success' : 'error');
    snack(ok ? `${what} скопирован` : 'Не получилось скопировать');
  };

  return (
    <Drawer opened onClose={onClose} position="bottom" size="auto" radius="lg"
      title={<Text fw={700} size="lg">Claude</Text>}
      styles={{ body: { paddingBottom: 'calc(16px + var(--monty-safe-bottom))' } }}>
      <Stack gap="md">
        <Text size="sm" c="dimmed">
          Claude сможет читать операции, бюджет и аналитику и отвечать на вопросы вроде «сколько ушло на такси за три месяца».
          Только чтение: записывать и менять он ничего не может. «Отложенные» он не видит.
        </Text>

        <Stack gap={6}>
          <Text fw={600}>1. Добавьте коннектор</Text>
          <Text size="sm">В Claude: Настройки → Коннекторы → Добавить свой коннектор. Название любое, адрес:</Text>
          <Code block fz="sm" style={{ whiteSpace: 'nowrap', overflowX: 'auto' }}>{status.data?.server_url ?? '…'}</Code>
          <Button size="sm" variant="light" disabled={!status.data}
            onClick={() => status.data && void copy(status.data.server_url, 'Адрес')}>
            Скопировать адрес
          </Button>
        </Stack>

        <Stack gap={6}>
          <Text fw={600}>2. Войдите кодом</Text>
          <Text size="sm">Claude откроет страницу Монти и попросит код. Код одноразовый и действует 10 минут.</Text>
          {link.data ? (
            <Group gap="xs" wrap="nowrap">
              <Text ff="monospace" fz={28} fw={700} style={{ letterSpacing: 3, flex: 1 }}>{link.data.code}</Text>
              <Button size="xs" variant="light" onClick={() => void copy(link.data.code, 'Код')}>Копировать</Button>
            </Group>
          ) : null}
          <Button size="md" variant={link.data ? 'light' : 'filled'} loading={link.isPending}
            onClick={() => link.mutate(undefined, handlers('Не получилось получить код'))}>
            {link.data ? 'Новый код' : 'Получить код'}
          </Button>
          {expires && <Text size="xs" c="dimmed">Действует до {expires.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}</Text>}
        </Stack>

        {connected > 0 && (
          <Stack gap={6}>
            <Text size="sm">Подключено устройств и аккаунтов Claude: {connected}</Text>
            <Button size="md" variant="light" color="red" loading={disconnect.isPending}
              onClick={() => disconnect.mutate(undefined, handlers('Не получилось отключить'))}>
              Отключить Claude
            </Button>
          </Stack>
        )}
      </Stack>
    </Drawer>
  );
}
