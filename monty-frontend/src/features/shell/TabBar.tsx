import { useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Box, Text, UnstyledButton } from '@mantine/core';
import { IconPlus } from '@tabler/icons-react';
import { haptic } from '../../lib/telegram';
import { SketchFrame, SketchUnderline } from '../../ui';
import { useVoiceInput } from '../voice/VoiceContext';
import { LEFT_TABS, RIGHT_TABS, isActive, type NavItem } from './nav';

const LONG_PRESS_MS = 450;

/** Bottom navigation on phones: four tabs and the add button in the middle. */
export function TabBar({ pathname, onNavigate }: { pathname: string; onNavigate: (path: string) => void }) {
  const tab = (item: NavItem) => (
    <TabButton key={item.path} item={item} active={isActive(item, pathname)} onClick={() => onNavigate(item.path)} />
  );
  return (
    <Box
      component="nav"
      hiddenFrom="sm"
      aria-label="Разделы"
      style={{
        position: 'fixed',
        left: 0,
        right: 0,
        bottom: 0,
        zIndex: 150,
        height: 'calc(var(--monty-tabbar-h) + var(--monty-safe-bottom))',
        paddingBottom: 'var(--monty-safe-bottom)',
        display: 'grid',
        gridTemplateColumns: 'repeat(5, 1fr)',
        alignItems: 'center',
        background: 'color-mix(in srgb, var(--monty-surface) 92%, transparent)',
        backdropFilter: 'saturate(140%) blur(16px)',
        WebkitBackdropFilter: 'saturate(140%) blur(16px)',
        borderTop: '1px solid var(--monty-separator)',
      }}
    >
      {LEFT_TABS.map(tab)}
      <AddButton />
      {RIGHT_TABS.map(tab)}
    </Box>
  );
}

function TabButton({ item, active, onClick }: { item: NavItem; active: boolean; onClick: () => void }) {
  return (
    <UnstyledButton
      onClick={onClick}
      aria-current={active ? 'page' : undefined}
      style={{
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 2,
        color: active ? 'var(--monty-text)' : 'var(--monty-hint)',
      }}
    >
      <item.icon size={24} stroke={active ? 2.1 : 1.7} />
      <Text fz={10} fw={active ? 600 : 500} lh={1.2}>{item.label}</Text>
      <Box h={10} style={{ lineHeight: 0 }}>
        {active && <SketchUnderline key={item.path} width={28} strokeWidth={2.4} seed={item.label.length} delay={0} />}
      </Box>
    </UnstyledButton>
  );
}

/** Tap → add form; hold → voice input (starts recording right away). */
function AddButton() {
  const navigate = useNavigate();
  const openVoice = useVoiceInput();
  const timer = useRef<number | null>(null);
  const longPressed = useRef(false);

  const clear = () => {
    if (timer.current !== null) {
      window.clearTimeout(timer.current);
      timer.current = null;
    }
  };

  return (
    <Box style={{ display: 'grid', placeItems: 'center', height: '100%' }}>
      <UnstyledButton
        aria-label="Добавить операцию (удерживайте для голосового ввода)"
        className="monty-pressable"
        onPointerDown={() => {
          longPressed.current = false;
          clear();
          timer.current = window.setTimeout(() => {
            longPressed.current = true;
            haptic('heavy');
            openVoice({ autoStart: true });
          }, LONG_PRESS_MS);
        }}
        onPointerUp={clear}
        onPointerLeave={clear}
        onPointerCancel={clear}
        onContextMenu={e => e.preventDefault()}
        onClick={() => {
          clear();
          if (longPressed.current) return;
          haptic('medium');
          navigate('/add');
        }}
        style={{
          position: 'relative',
          width: 52,
          height: 40,
          display: 'grid',
          placeItems: 'center',
          color: 'var(--monty-accent-text)',
          touchAction: 'manipulation',
          userSelect: 'none',
          WebkitUserSelect: 'none',
        }}
      >
        {/* Marker fill a touch off-register from its pencil outline, like a printed sketch. */}
        <Box aria-hidden style={{ position: 'absolute', inset: 0, transform: 'translate(1.5px, 1.5px)', borderRadius: 14, background: 'var(--monty-accent)' }} />
        <SketchFrame size={{ width: 52, height: 40 }} radius={14} seed={5} color="var(--monty-text)" opacity={0.8} />
        <IconPlus size={26} stroke={2.4} style={{ position: 'relative' }} />
      </UnstyledButton>
    </Box>
  );
}
