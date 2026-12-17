import { useNavigate } from 'react-router-dom';
import { Box, Group, Text, UnstyledButton } from '@mantine/core';
import { IconArrowDownLeft, IconArrowUpRight, IconMicrophone } from '@tabler/icons-react';
import { haptic } from '../../../lib/telegram';
import { SketchFrame } from '../../../ui';
import { useVoiceInput } from '../../voice/VoiceContext';

/** Expense, income and voice — one tap each, on pencil-framed paper tiles. */
export function QuickActions() {
  const navigate = useNavigate();
  const openVoice = useVoiceInput();
  const actions = [
    { label: 'Расход', icon: IconArrowUpRight, onClick: () => navigate('/add') },
    { label: 'Доход', icon: IconArrowDownLeft, onClick: () => navigate('/add?type=INCOME') },
    { label: 'Голосом', icon: IconMicrophone, onClick: () => openVoice() },
  ];
  return (
    <Group grow gap="sm">
      {actions.map((a, i) => (
        <UnstyledButton
          key={a.label}
          onClick={() => {
            haptic('light');
            a.onClick();
          }}
          className="monty-pressable"
          py={12}
          style={{
            position: 'relative',
            borderRadius: 16,
            background: 'var(--monty-surface)',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            gap: 6,
          }}
        >
          <SketchFrame radius={16} seed={30 + i} opacity={0.35} />
          <Box style={{ position: 'relative', width: 36, height: 36, display: 'grid', placeItems: 'center', color: 'var(--monty-accent)' }}>
            <Box aria-hidden style={{ position: 'absolute', inset: 1, transform: 'translate(1.5px, 1.5px)', borderRadius: '50%', background: 'var(--monty-accent-soft)' }} />
            <SketchFrame shape="ellipse" size={{ width: 36, height: 36 }} seed={40 + i} passes={1} strokeWidth={1.1} opacity={0.55} />
            <a.icon size={20} stroke={2} style={{ position: 'relative' }} />
          </Box>
          <Text size="xs" fw={600}>{a.label}</Text>
        </UnstyledButton>
      ))}
    </Group>
  );
}
