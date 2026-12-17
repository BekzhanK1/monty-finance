import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button, Drawer, Group, NumberInput, Stack, Text } from '@mantine/core';
import type { BudgetWithSpent } from '../../../types';
import { AmountText, CategoryIcon, groupTint, useMutationFeedback } from '../../../ui';
import { useUpdateBudgetLimit } from '../queries';

/** Edit one category's limit; jump to its transactions. */
export function BudgetSheet({ budget, onClose }: { budget: BudgetWithSpent | null; onClose: () => void }) {
  const navigate = useNavigate();
  const updateLimit = useUpdateBudgetLimit();
  const feedback = useMutationFeedback(onClose);
  const [value, setValue] = useState<number | string>('');
  const [lastId, setLastId] = useState<number | null>(null);

  // Reset the input when a different budget opens (state derived from props, no effect needed).
  if (budget && budget.category_id !== lastId) {
    setLastId(budget.category_id);
    setValue(budget.limit_amount);
  }

  const save = () => {
    if (!budget) return;
    const limit = typeof value === 'number' ? Math.max(0, Math.round(value)) : 0;
    updateLimit.mutate({ categoryId: budget.category_id, limitAmount: limit }, feedback('Не удалось сохранить лимит'));
  };

  return (
    <Drawer
      opened={budget !== null}
      onClose={onClose}
      position="bottom"
      size="auto"
      radius="lg"
      title={budget && (
        <Group gap="sm">
          <CategoryIcon icon={budget.category_icon} tint={groupTint(budget.group)} size={32} />
          <Text fw={700} size="lg">{budget.category_name}</Text>
        </Group>
      )}
      styles={{ body: { paddingBottom: 'calc(16px + var(--monty-safe-bottom))' } }}
    >
      {budget && (
        <Stack gap="md">
          <Group grow>
            <Stack gap={0}>
              <Text size="xs" style={{ color: 'var(--monty-hint)' }}>Потрачено</Text>
              <AmountText value={budget.spent} fw={700} fz="lg" />
            </Stack>
            {budget.group !== 'SAVINGS' && (
              <Stack gap={0}>
                <Text size="xs" style={{ color: 'var(--monty-hint)' }}>Осталось</Text>
                <AmountText value={budget.remaining} tone="auto" fw={700} fz="lg" />
              </Stack>
            )}
          </Group>
          <NumberInput
            label="Лимит на период"
            value={value}
            onChange={setValue}
            min={0}
            step={1000}
            thousandSeparator=" "
            suffix=" ₸"
            allowDecimal={false}
            allowNegative={false}
            size="md"
          />
          <Group grow>
            <Button
              variant="default"
              size="md"
              onClick={() => {
                onClose();
                navigate(`/transactions?category_id=${budget.category_id}`);
              }}
            >
              Операции
            </Button>
            <Button size="md" loading={updateLimit.isPending} onClick={save}>
              Сохранить
            </Button>
          </Group>
        </Stack>
      )}
    </Drawer>
  );
}
