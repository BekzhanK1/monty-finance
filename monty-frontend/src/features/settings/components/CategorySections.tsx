import { Text } from '@mantine/core';
import type { BudgetConfig } from '../../../types';
import { CategoryIcon, formatMoney, GROUP_LABEL, groupTint, ListRow, Section, type BudgetGroup } from '../../../ui';
import { draftFromBudget, groupCategories, newDraft } from '../settings';
import type { CategoryDraft } from '../types';

interface CategorySectionsProps {
  budgets: BudgetConfig[];
  onEdit: (draft: CategoryDraft) => void;
}

/** One section per budget group; "Добавить" creates a category right in that group. */
export function CategorySections({ budgets, onEdit }: CategorySectionsProps) {
  const groups = groupCategories(budgets);
  const add = (group: BudgetGroup) => ({ label: 'Добавить', onClick: () => onEdit(newDraft(group)) });

  if (groups.length === 0) {
    return (
      <Section title="Категории" action={add('BASE')}>
        <ListRow title="Категорий пока нет" subtitle="Добавьте первую, например «Продукты»" />
      </Section>
    );
  }
  return (
    <>
      {groups.map(({ group, items }) => (
        <Section key={group} title={GROUP_LABEL[group]} action={add(group)}>
          {items.map((b, i) => (
            <ListRow key={b.category_id} divider={i > 0} chevron onClick={() => onEdit(draftFromBudget(b))}
              leading={<CategoryIcon icon={b.category_icon} tint={groupTint(group)} />}
              title={b.category_name}
              trailing={b.limit_amount > 0
                ? <Text fw={600}>{formatMoney(b.limit_amount)}</Text>
                : group === 'INCOME' ? undefined : <Text style={{ color: 'var(--monty-hint)' }}>Без лимита</Text>} />
          ))}
        </Section>
      ))}
    </>
  );
}
