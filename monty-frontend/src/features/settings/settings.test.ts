import { describe, expect, it } from 'vitest';
import type { BudgetConfig } from '../../types';
import { withLimits, draftFromBudget, draftProblem, formatGoalDate, groupCategories, newDraft, plannedSpending, settingAmount, settingProblem } from './settings';

const row = (id: number, group: string, limit: number): BudgetConfig => ({
  category_id: id, category_name: `c${id}`, category_icon: '🛒', group, type: 'EXPENSE', limit_amount: limit,
});

describe('categories', () => {
  const budgets = [row(1, 'COMFORT', 30_000), row(2, 'BASE', 100_000), row(3, 'SAVINGS', 50_000), row(4, 'BASE', 20_000)];

  it('groups in canonical order and skips empty groups', () => {
    expect(groupCategories(budgets).map(g => [g.group, g.items.map(i => i.category_id)])).toEqual([
      ['BASE', [2, 4]], ['COMFORT', [1]], ['SAVINGS', [3]],
    ]);
  });

  it('plans spending from base and comfort only', () => {
    expect(plannedSpending(budgets)).toBe(150_000);
  });

  it('turns unknown server values into safe defaults', () => {
    expect(draftFromBudget({ ...row(9, 'WEIRD', 0), type: 'OTHER' })).toMatchObject({ group: 'BASE', type: 'EXPENSE' });
  });

  it('makes income categories for the income group', () => {
    expect(newDraft('INCOME')).toMatchObject({ id: null, type: 'INCOME', group: 'INCOME' });
  });
});

describe('draftProblem', () => {
  it.each([
    [{ name: '  ' }, 'Введите название'],
    [{ icon: '' }, 'Добавьте эмодзи'],
    [{ limit: -1 }, 'Лимит не может быть отрицательным'],
    [{}, null],
  ])('%o', (patch, problem) => {
    expect(draftProblem({ ...newDraft('BASE'), name: 'Кафе', ...patch })).toBe(problem);
  });
});

describe('setting values', () => {
  it('reads amounts defensively', () => {
    expect(settingAmount('250000')).toBe(250_000);
    expect(settingAmount('')).toBe(0);
    expect(settingAmount(undefined)).toBe(0);
    expect(settingAmount('abc')).toBe(0);
  });

  it('formats the goal date in Russian or says it is missing', () => {
    expect(formatGoalDate('2026-12-31')).toBe('31 декабря 2026');
    expect(formatGoalDate('')).toBeNull();
    expect(formatGoalDate('31.12.2026')).toBeNull();
  });
});

describe('settingProblem', () => {
  it.each([
    ['expected_income', '450000', null],
    ['expected_income', '', 'Введите целое число'],
    ['expected_income', '12.5', 'Введите целое число'],
    ['salary_day', '10', null],
    ['salary_day', '0', 'День месяца — от 1 до 31'],
    ['salary_day', '32', 'День месяца — от 1 до 31'],
    ['target_date', '2027-06-01', null],
    ['target_date', '', 'Выберите дату'],
  ] as const)('%s = %j', (key, value, problem) => {
    expect(settingProblem(key, value)).toBe(problem);
  });
});

it('withLimits keeps categories that have no limit yet', () => {
  const categories = [
    { id: 1, name: 'Продукты', icon: '🛒', group: 'BASE' as const, type: 'EXPENSE' as const },
    { id: 7, name: 'Зарплата', icon: '💰', group: 'INCOME' as const, type: 'INCOME' as const },
  ];
  expect(withLimits(categories, [row(1, 'BASE', 120_000)]).map(b => [b.category_id, b.limit_amount])).toEqual([[1, 120_000], [7, 0]]);
});
