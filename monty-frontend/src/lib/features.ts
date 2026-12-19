/**
 * Features switched off until the family uses them. Keep in step with the backend flag
 * NOTIFICATIONS_ENABLED (monty-backend/app/core/config.py): with it off the backend answers 404,
 * so the UI must not show or call it.
 */
export const FEATURES = {
  notifications: false,
} as const;
