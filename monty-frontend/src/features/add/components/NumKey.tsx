import { UnstyledButton } from '@mantine/core';
import { IconBackspace } from '@tabler/icons-react';
import type { NumpadKey } from '../amountExpression';

/** One numpad key; operators in the accent colour. */
export function NumKey({ k, onPress }: { k: NumpadKey; onPress: (k: NumpadKey) => void }) {
  const label = k === 'back' ? <IconBackspace size={22} /> : k === 'clear' ? 'C' : k === '-' ? '−' : k;
  const isOp = k === '+' || k === '-' || k === 'back' || k === 'clear';
  return (
    <UnstyledButton
      onClick={() => onPress(k)}
      aria-label={k === 'back' ? 'Стереть' : k === 'clear' ? 'Очистить' : k === '-' ? 'Минус' : k === '+' ? 'Плюс' : k}
      className="monty-pressable monty-tabular"
      h={52}
      style={{
        borderRadius: 12,
        display: 'grid',
        placeItems: 'center',
        fontSize: 22,
        fontWeight: 500,
        background: isOp ? 'color-mix(in srgb, var(--monty-text) 8%, var(--monty-surface))' : 'var(--monty-surface)',
        color: isOp ? 'var(--monty-accent)' : 'var(--monty-text)',
        userSelect: 'none',
      }}
    >
      {label}
    </UnstyledButton>
  );
}
