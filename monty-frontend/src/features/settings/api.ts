import { categoriesApi, settingsApi } from '../../services/finance';
import type { CategoryDraft, SettingKey } from './types';

/** Category fields and its monthly limit live in two endpoints; save them as one action. */
async function saveCategory(d: CategoryDraft): Promise<void> {
  const body = { name: d.name.trim(), icon: d.icon.trim(), group: d.group, type: d.type };
  const id = d.id === null ? (await categoriesApi.create(body)).id : (await categoriesApi.update(d.id, body)).id;
  await settingsApi.updateBudget(id, d.limit);
}

export const settingsPageApi = {
  budgetConfigs: settingsApi.getBudgets,
  updateSetting: ({ key, value }: { key: SettingKey; value: string }) => settingsApi.update(key, value),
  saveCategory,
  deleteCategory: (id: number) => categoriesApi.delete(id),
};
