import { AxiosError, AxiosHeaders } from 'axios';
import { describe, expect, it } from 'vitest';
import { apiErrorMessage, NETWORK_ERROR_MESSAGE } from './apiError';

function withResponse(data: unknown) {
  const config = { headers: new AxiosHeaders() };
  return new AxiosError('x', 'ERR', config, null, { data, status: 422, statusText: '', headers: {}, config });
}

describe('apiErrorMessage', () => {
  it('uses the server detail when it is text', () => {
    expect(apiErrorMessage(withResponse({ detail: 'Фото больше 5 МБ.' }), 'fallback')).toBe('Фото больше 5 МБ.');
  });

  it('falls back when detail is a validation list', () => {
    expect(apiErrorMessage(withResponse({ detail: [{ msg: 'bad' }] }), 'Не сохранилось')).toBe('Не сохранилось');
  });

  it('says there is no connection when the request never got a response', () => {
    expect(apiErrorMessage(new AxiosError('Network Error'), 'fallback')).toBe(NETWORK_ERROR_MESSAGE);
  });

  it('falls back for non-axios errors', () => {
    expect(apiErrorMessage(new Error('boom'), 'fallback')).toBe('fallback');
  });
});
