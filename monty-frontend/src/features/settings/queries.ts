import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { financeKeys, invalidateMoneyQueries } from '../finance/queries';
import { settingsPageApi } from './api';

export const useBudgetConfigs = () =>
  useQuery({ queryKey: financeKeys.budgetConfigs(), queryFn: settingsPageApi.budgetConfigs });

/** Settings feed the budget period and the goal, so money views recompute too. */
export function useUpdateSetting() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: settingsPageApi.updateSetting,
    onSuccess: () => Promise.all([
      queryClient.invalidateQueries({ queryKey: financeKeys.settings() }),
      invalidateMoneyQueries(queryClient),
    ]),
  });
}

/** Categories show up in budgets, pickers and history. */
function useCategoryMutation<TArgs>(fn: (args: TArgs) => Promise<unknown>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: () => Promise.all([
      queryClient.invalidateQueries({ queryKey: financeKeys.budgetConfigs() }),
      queryClient.invalidateQueries({ queryKey: financeKeys.categories() }),
      invalidateMoneyQueries(queryClient),
    ]),
  });
}

export const useSaveCategory = () => useCategoryMutation(settingsPageApi.saveCategory);
export const useDeleteCategory = () => useCategoryMutation(settingsPageApi.deleteCategory);
