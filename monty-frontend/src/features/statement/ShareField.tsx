import { useState } from 'react';
import { Button, NumberInput } from '@mantine/core';
import { formatMoney } from '../../ui';

interface ShareFieldProps {
  /** The whole payment in tenge. */
  full: number;
  /** null = all of it is ours. */
  value: number | null;
  onChange: (share: number | null) => void;
}

/** One paid for everybody: only our part goes to the budget. */
export function ShareField({ full, value, onChange }: ShareFieldProps) {
  const [opened, setOpened] = useState(value !== null);
  if (!opened) {
    return <Button variant="subtle" size="compact-xs" style={{ alignSelf: 'center' }} onClick={() => setOpened(true)}>Платили за всех?</Button>;
  }
  return (
    <NumberInput label="Моя часть, ₸" description={`Всего ${formatMoney(full)}. Пусто — вся сумма`} radius="lg" size="md"
      autoFocus={value === null} value={value ?? ''} min={1} max={full} clampBehavior="strict"
      allowDecimal={false} allowNegative={false} thousandSeparator=" " hideControls inputMode="numeric"
      onChange={next => { const share = Number(next); onChange(share > 0 ? share : null); }} />
  );
}
