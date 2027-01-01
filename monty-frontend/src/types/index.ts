export interface User {
  user_id: number;
  telegram_id: number;
  first_name: string;
  is_active: boolean;
}

export interface Category {
  id: number;
  name: string;
  group: 'BASE' | 'COMFORT' | 'SAVINGS' | 'INCOME';
  type: 'EXPENSE' | 'INCOME';
  icon: string;
}

export interface BudgetWithSpent {
  category_id: number;
  category_name: string;
  category_icon: string;
  group: string;
  limit_amount: number;
  spent: number;
  remaining: number;
}

export interface DashboardResponse {
  total_savings_goal: number;
  current_savings: number;
  budgets: BudgetWithSpent[];
  /** Inclusive salary-to-salary period, `YYYY-MM-DD`. */
  period_start?: string;
  period_end?: string;
  /** Spent today (local day) in budgeted BASE/COMFORT categories. */
  spent_today?: number;
  /** Card spending is known up to this day; null until the first statement. */
  statements_until?: string | null;
}

export interface Goal {
  target_amount: number;
  target_date: string;
  current_savings: number;
  progress_percent: number;
  days_remaining: number;
  days_passed?: number;
  daily_needed: number;
  /** What to put aside per month to reach the goal on its date. */
  monthly_needed: number;
}

export interface Transaction {
  id: string;
  user_id: number;
  category_id: number;
  amount: number;
  transaction_date: string;
  comment: string | null;
  source?: TransactionSource;
  raw_text?: string | null;
}

export type TransactionSource = 'manual' | 'voice' | 'siri' | 'bot' | 'statement';

export interface TransactionInput {
  category_id: number;
  amount: number;
  comment?: string;
  /** Local date `YYYY-MM-DD`; omitted means now. */
  transaction_date?: string | null;
  source?: 'manual' | 'voice';
  raw_text?: string;
}

export interface VoiceDraft {
  amount: number;
  category_id: number;
  category_name: string;
  category_icon: string;
  type: 'EXPENSE' | 'INCOME';
  comment: string;
  transaction_date: string | null;
}

export interface VoiceParseResponse {
  text: string;
  drafts: VoiceDraft[];
}

export type StatementBank = 'kaspi' | 'freedom';

export interface StatementItem {
  op_date: string;
  /** Signed, in tiyn. */
  amount: number;
  kind: string;
  details: string;
  /** Number among equal operations of the same day. */
  ordinal: number;
  category_id: number | null;
  skipped: boolean;
  note: string | null;
  /** Needs a person's eyes: undecided, guessed by AI, a refund or a possible duplicate. */
  review: boolean;
  /** The person's own name for this counterparty. */
  comment: string | null;
  /** A hand-typed transaction that looks like this operation. */
  duplicate_of: string | null;
}

/** A PDF shared to the bot that is not recorded yet. */
export interface PendingStatement {
  bank: StatementBank;
  covered_until: string;
  telegram_file_id: string;
}

export interface StatementParseResponse {
  bank: StatementBank;
  account: string;
  since: string;
  covered_until: string;
  already_imported: number;
  items: StatementItem[];
}

export interface StatementImport {
  bank: StatementBank;
  account: string;
  covered_until: string;
  /** `category_id: null` means "not an expense": remembered, but not recorded. */
  items: (Omit<StatementItem, 'skipped' | 'note' | 'review'> & {
    /** Whole tenge to record when only a part of the payment is ours. */
    share: number | null;
  })[];
}

export interface Settings {
  target_amount: string;
  target_date: string;
  salary_day: string;
  /** Income expected per salary period, ₸; '' when not set. */
  expected_income: string;
}

export interface BudgetConfig {
  category_id: number;
  category_name: string;
  category_icon: string;
  group: string;
  type: string;
  limit_amount: number;
}

export interface CategoryInput {
  name: string;
  group: 'BASE' | 'COMFORT' | 'SAVINGS' | 'INCOME';
  type: 'EXPENSE' | 'INCOME';
  icon: string;
}

export type NotificationId = 'morning' | 'evening';

export interface NotificationItem {
  id: NotificationId;
  enabled: boolean;
  /** Local (Almaty) time, `HH:MM`. */
  time: string;
}

export interface NotificationSettings {
  items: NotificationItem[];
  /** Append an AI comment to the evening summary. */
  evening_ai: boolean;
}
