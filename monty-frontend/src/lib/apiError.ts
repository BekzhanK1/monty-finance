import axios from 'axios';

export const NETWORK_ERROR_MESSAGE = 'Нет связи с сервером. Проверьте интернет.';

/** The one place that turns an API failure into text for the user (H-12). */
export function apiErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError(error)) {
    const detail: unknown = error.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (!error.response) return NETWORK_ERROR_MESSAGE;
  }
  return fallback;
}
