import { Outlet, useLocation, useNavigate } from 'react-router-dom';
import { AppShell, Button, Stack, Text, UnstyledButton } from '@mantine/core';
import { IconMicrophone, IconPlus } from '@tabler/icons-react';
import { haptic } from '../../lib/telegram';
import { useVoiceInput } from '../voice/VoiceContext';
import { ALL_TABS, isActive } from './nav';
import { TabBar } from './TabBar';

/** The app shell: a side menu on wide screens, the tab bar on phones. */
export function Layout() {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const openVoice = useVoiceInput();
  // Food and Journal render their own bottom tabs.
  const showTabBar = !pathname.startsWith('/food') && !pathname.startsWith('/journal');

  const go = (path: string) => {
    if (path !== pathname) haptic('selection');
    navigate(path);
  };

  return (
    <AppShell
      navbar={{ width: 240, breakpoint: 'sm', collapsed: { mobile: true } }}
      padding={0}
      styles={{ main: { background: 'var(--monty-bg)', minHeight: '100dvh' } }}
    >
      <AppShell.Navbar p="md" style={{ background: 'var(--monty-surface)', borderRight: '1px solid var(--monty-separator)' }}>
        <Text fw={600} fz={24} px="sm" mb="lg" style={{ fontFamily: 'var(--monty-font-serif)' }}>Монти</Text>
        <Stack gap={4}>
          {ALL_TABS.map(item => {
            const active = isActive(item, pathname);
            return (
              <UnstyledButton
                key={item.path}
                onClick={() => go(item.path)}
                className="monty-pressable"
                px="sm"
                py={10}
                style={{
                  borderRadius: 12,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 12,
                  background: active ? 'var(--monty-accent-soft)' : 'transparent',
                  color: active ? 'var(--monty-text)' : 'var(--monty-hint)',
                  fontWeight: active ? 600 : 500,
                }}
              >
                <item.icon size={20} />
                {item.label}
              </UnstyledButton>
            );
          })}
        </Stack>
        <Stack gap="xs" mt="xl">
          <Button leftSection={<IconPlus size={18} />} onClick={() => navigate('/add')}>Добавить</Button>
          <Button variant="light" leftSection={<IconMicrophone size={18} />} onClick={() => openVoice()}>Голосом</Button>
        </Stack>
      </AppShell.Navbar>

      <AppShell.Main>
        <Outlet />
      </AppShell.Main>

      {showTabBar && <TabBar pathname={pathname} onNavigate={go} />}
    </AppShell>
  );
}
