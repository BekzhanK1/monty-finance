import type { BudgetGroup } from '../../ui';

export type CategoryKind = 'EXPENSE' | 'INCOME';

/** What the category sheet edits; `id: null` is a new category. */
export interface CategoryDraft {
  id: number | null;
  name: string;
  icon: string;
  group: BudgetGroup;
  type: CategoryKind;
  /** Limit per salary period, ₸; 0 means no limit. */
  limit: number;
}

/** Settings keys the backend accepts. */
export type SettingKey = 'expected_income' | 'salary_day' | 'target_amount' | 'target_date';
