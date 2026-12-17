/**
 * Services switched off until the family uses them. Keep in step with the backend flags
 * JOURNAL_ENABLED and NOTIFICATIONS_ENABLED (monty-backend/app/core/config.py): with a flag off
 * the backend answers 404, so the UI must not show or call that service.
 */
export const FEATURES = {
  journal: false,
  notifications: false,
} as const;
