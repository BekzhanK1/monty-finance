import type { BudgetConfig, Category } from '../../types';
import type { BudgetGroup } from '../../ui';
import type { CategoryDraft, CategoryKind, SettingKey } from './types';

export const GROUP_ORDER: BudgetGroup[] = ['BASE', 'COMFORT', 'SAVINGS', 'INCOME'];
/** Groups whose limits make up the monthly spending plan. */
const SPENDING_GROUPS: BudgetGroup[] = ['BASE', 'COMFORT'];

export function isBudgetGroup(value: string): value is BudgetGroup {
  return (GROUP_ORDER as string[]).includes(value);
}

function isCategoryKind(value: string): value is CategoryKind {
  return value === 'EXPENSE' || value === 'INCOME';
}

/**
 * Every category with its limit. `/settings/budgets` lists only categories that have a limit
 * record, so categories are the source of the list and limits are looked up by id.
 */
export function withLimits(categories: Category[], budgets: BudgetConfig[]): BudgetConfig[] {
  const limits = new Map(budgets.map(b => [b.category_id, b.limit_amount]));
  return categories.map(c => ({
    category_id: c.id,
    category_name: c.name,
    category_icon: c.icon,
    group: c.group,
    type: c.type,
    limit_amount: limits.get(c.id) ?? 0,
  }));
}

export interface CategoryGroup {
  group: BudgetGroup;
  items: BudgetConfig[];
}

/** Categories by group in the canonical order; empty groups are left out. */
export function groupCategories(budgets: BudgetConfig[]): CategoryGroup[] {
  return GROUP_ORDER
    .map(group => ({ group, items: budgets.filter(b => b.group === group) }))
    .filter(g => g.items.length > 0);
}

/** Sum of BASE and COMFORT limits: what the categories plan to spend per period. */
export function plannedSpending(budgets: BudgetConfig[]): number {
  return budgets
    .filter(b => isBudgetGroup(b.group) && SPENDING_GROUPS.includes(b.group))
    .reduce((sum, b) => sum + b.limit_amount, 0);
}

/** Sum of SAVINGS limits: what the categories plan to put aside per period. */
export function plannedSavings(budgets: BudgetConfig[]): number {
  return budgets.filter(b => b.group === 'SAVINGS').reduce((sum, b) => sum + b.limit_amount, 0);
}

/** Expected income not yet given a job by the plan; null when the income is not set. */
export function unallocated(expectedIncome: number, spending: number, savings: number): number | null {
  return expectedIncome > 0 ? expectedIncome - spending - savings : null;
}

/** Income categories are always "Доход"; everything else is an expense. */
export function kindForGroup(group: BudgetGroup): CategoryKind {
  return group === 'INCOME' ? 'INCOME' : 'EXPENSE';
}

export function draftFromBudget(b: BudgetConfig): CategoryDraft {
  return {
    id: b.category_id,
    name: b.category_name,
    icon: b.category_icon,
    group: isBudgetGroup(b.group) ? b.group : 'BASE',
    type: isBudgetGroup(b.group) ? kindForGroup(b.group) : isCategoryKind(b.type) ? b.type : 'EXPENSE',
    limit: b.limit_amount,
  };
}

export function newDraft(group: BudgetGroup): CategoryDraft {
  return { id: null, name: '', icon: '📦', group, type: kindForGroup(group), limit: 0 };
}

/** The first problem with a draft, in words for the user; null when it can be saved. */
export function draftProblem(d: CategoryDraft): string | null {
  if (d.name.trim() === '') return 'Введите название';
  if (d.icon.trim() === '') return 'Добавьте эмодзи';
  if (!Number.isFinite(d.limit) || d.limit < 0) return 'Лимит не может быть отрицательным';
  return null;
}

/** Whole tenge from a stored setting; 0 when it is empty or garbage. */
export function settingAmount(value: string | undefined): number {
  const n = Number.parseInt(value ?? '', 10);
  return Number.isFinite(n) && n > 0 ? n : 0;
}

/** "31 декабря 2026" for a YYYY-MM-DD setting; null when it is empty or malformed. */
export function formatGoalDate(value: string | undefined): string | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value ?? '');
  if (!m) return null;
  const date = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  return date.toLocaleDateString('ru-RU', { day: 'numeric', month: 'long', year: 'numeric' }).replace(/\s*г\.$/, '');
}

const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

/** The first problem with a setting value, in words for the user; null when it can be saved. */
export function settingProblem(key: SettingKey, value: string): string | null {
  if (key === 'target_date') return DATE_RE.test(value) ? null : 'Выберите дату';
  if (!/^\d+$/.test(value)) return 'Введите целое число';
  const n = Number(value);
  if (key === 'salary_day' && (n < 1 || n > 31)) return 'День месяца — от 1 до 31';
  return null;
}
