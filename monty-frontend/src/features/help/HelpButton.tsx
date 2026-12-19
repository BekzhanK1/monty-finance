import { ActionIcon } from '@mantine/core';
import { IconHelpCircle } from '@tabler/icons-react';
import { useNavigate } from 'react-router-dom';
import { haptic } from '../../lib/telegram';

/** "?" in a page header: opens «Как считает Монти» at the section about this screen. */
export function HelpButton({ topic }: { topic: string }) {
  const navigate = useNavigate();
  return (
    <ActionIcon variant="subtle" size={44} radius="xl" aria-label="Как это считается"
      onClick={() => { haptic('light'); navigate(`/how#${topic}`); }}>
      <IconHelpCircle size={24} stroke={1.6} style={{ color: 'var(--monty-hint)' }} />
    </ActionIcon>
  );
}
