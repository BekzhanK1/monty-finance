import { apiErrorMessage } from '../../lib/apiError';
import { haptic } from '../../lib/telegram';
import { useSnackbar } from '../../ui';

/** Callbacks for `mutate`: success haptic and `onDone` only after the server confirmed; errors are shown. */
export function useMutationFeedback(onDone: () => void) {
  const snack = useSnackbar();
  return (fallback: string) => ({
    onSuccess: () => {
      haptic('success');
      onDone();
    },
    onError: (e: unknown) => {
      haptic('error');
      snack(apiErrorMessage(e, fallback), { duration: 6000 });
    },
  });
}
