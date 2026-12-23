import type {
  BudgetConfig,
  Category,
  CategoryInput,
  DashboardResponse,
  Goal,
  NotificationId,
  NotificationSettings,
  Settings,
  PendingStatement, StatementBank,
  StatementImport,
  StatementParseResponse,
  Transaction,
  TransactionInput,
  User,
  VoiceParseResponse,
} from '../types';
import api from './http';

export const authApi = {
  dev: async () => {
    const { data } = await api.post('/auth/dev');
    if (data.access_token) {
      localStorage.setItem('access_token', data.access_token);
    }
    return data;
  },
  telegram: async (initData: string) => {
    const { data } = await api.post('/auth/telegram', { initData });
    if (data.access_token) {
      localStorage.setItem('access_token', data.access_token);
    }
    return data;
  },
  me: async () => {
    const { data } = await api.get<User>('/auth/me');
    return data;
  },
};

export const categoriesApi = {
  getAll: async () => {
    const { data } = await api.get<Category[]>('/categories');
    return data;
  },
  create: async (category: CategoryInput) => {
    const { data } = await api.post<Category>('/categories', category);
    return data;
  },
  update: async (id: number, category: Partial<CategoryInput>) => {
    const { data } = await api.put<Category>(`/categories/${id}`, category);
    return data;
  },
  delete: async (id: number) => {
    const { data } = await api.delete(`/categories/${id}`);
    return data;
  },
};

export const transactionsApi = {
  create: async (categoryId: number, amount: number, comment?: string) => {
    const { data } = await api.post<Transaction>('/transactions', {
      category_id: categoryId,
      amount,
      comment,
    });
    return data;
  },
  createOne: async (item: TransactionInput) => {
    const { data } = await api.post<Transaction>('/transactions', item);
    return data;
  },
  createBulk: async (items: TransactionInput[]) => {
    const { data } = await api.post<Transaction[]>('/transactions/bulk', { items });
    return data;
  },
  getAll: async (params?: { category_id?: number; start_date?: string; end_date?: string; search?: string }) => {
    const { data } = await api.get<Transaction[]>('/transactions', { params });
    return data;
  },
  update: async (id: string, payload: { category_id?: number; amount?: number; comment?: string }) => {
    const { data } = await api.patch<Transaction>(`/transactions/${id}`, payload);
    return data;
  },
  delete: async (id: string) => {
    await api.delete(`/transactions/${id}`);
  },
  /** Dates are local days, both inclusive; leave both out for the whole history. */
  exportTable: async (range: { start_date?: string; end_date?: string }) => {
    const { data } = await api.get<string>('/transactions/export/csv', {
      params: { ...range, format: 'tsv' },
      responseType: 'text',
    });
    return data;
  },
  downloadCsv: async (range: { start_date?: string; end_date?: string }) => {
    const { data } = await api.get<Blob>('/transactions/export/csv', { params: range, responseType: 'blob' });
    const url = URL.createObjectURL(data);
    const a = document.createElement('a');
    a.href = url;
    a.download = `monty_${range.start_date ?? 'start'}_${range.end_date ?? 'today'}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  },
};

/** Hidden expenses ("Отложенные"): invisible everywhere until revealed. Only the author sees their own. */
export const deferredApi = {
  list: async () => {
    const { data } = await api.get<Transaction[]>('/transactions/hidden');
    return data;
  },
  create: async (item: TransactionInput) => {
    const { data } = await api.post<Transaction>('/transactions/hidden', item);
    return data;
  },
  reveal: async (id: string) => {
    const { data } = await api.post<Transaction>(`/transactions/hidden/${id}/reveal`);
    return data;
  },
  delete: async (id: string) => {
    await api.delete(`/transactions/hidden/${id}`);
  },
};

export const budgetsApi = {
  current: async () => {
    const { data } = await api.get<DashboardResponse>('/budgets/current');
    return data;
  },
};

export const goalsApi = {
  get: async () => {
    const { data } = await api.get<Goal>('/goals');
    return data;
  },
};

export const settingsApi = {
  get: async () => {
    const { data } = await api.get<Settings>('/settings');
    return data;
  },
  update: async (key: string, value: string) => {
    const { data } = await api.post('/settings', { key, value });
    return data;
  },
  getBudgets: async () => {
    const { data } = await api.get<BudgetConfig[]>('/settings/budgets');
    return data;
  },
  updateBudget: async (categoryId: number, limitAmount: number) => {
    const { data } = await api.post('/settings/budgets', { category_id: categoryId, limit_amount: limitAmount });
    return data;
  },
  getNotifications: async () => {
    const { data } = await api.get<NotificationSettings>('/settings/notifications');
    return data;
  },
  updateNotifications: async (payload: NotificationSettings) => {
    const { data } = await api.put<NotificationSettings>('/settings/notifications', payload);
    return data;
  },
  testNotification: async (id: NotificationId) => {
    const { data } = await api.post(`/settings/notifications/${id}/test`);
    return data;
  },
};

export const digestApi = {
  send: async () => {
    const { data } = await api.post('/digest/send');
    return data;
  },
};

export const voiceApi = {
  /** Audio recording or typed text → drafts. Nothing is saved server-side. */
  parse: async (input: { audio: Blob; filename: string } | { text: string }) => {
    const form = new FormData();
    if ('audio' in input) {
      form.append('audio', input.audio, input.filename);
    } else {
      form.append('text', input.text);
    }
    // The shared client defaults to JSON, which would make axios serialize FormData into JSON.
    const { data } = await api.post<VoiceParseResponse>('/voice/parse', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60_000,
    });
    return data;
  },
};

export const statementsApi = {
  /** Bank PDF, picked here or already shared to the bot → operations to review. Nothing is saved server-side. */
  parse: async (source: { bank: StatementBank; file: File } | { telegramFileId: string }) => {
    const form = new FormData();
    if ('file' in source) {
      form.append('bank', source.bank);
      form.append('file', source.file);
    } else {
      form.append('telegram_file_id', source.telegramFileId);
    }
    const { data } = await api.post<StatementParseResponse>('/statements/parse', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60_000,
    });
    return data;
  },
  pending: async () => {
    const { data } = await api.get<PendingStatement[]>('/statements/pending');
    return data;
  },
  forgetPending: async (telegramFileId: string) => {
    await api.delete('/statements/pending', { params: { telegram_file_id: telegramFileId } });
  },
  import: async (payload: StatementImport) => {
    const { data } = await api.post<{ saved: number; skipped: number }>('/statements/import', payload, { timeout: 60_000 });
    return data;
  },
};
