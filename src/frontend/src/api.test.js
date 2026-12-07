import { vi } from 'vitest';

vi.mock('aws-amplify/auth', () => ({
  fetchAuthSession: vi.fn(async () => ({ tokens: { idToken: { toString: () => 'ID_TOKEN' } } })),
}));

import { authFetch } from './api';

test('authFetch sends the Cognito ID token in the Authorization header', async () => {
  globalThis.fetch = vi.fn(async () => ({ ok: true }));
  await authFetch('https://api.example.com/prod/', 'createfacelivenesssession');
  expect(fetch).toHaveBeenCalledWith(
    'https://api.example.com/prod/createfacelivenesssession',
    expect.objectContaining({ headers: expect.objectContaining({ Authorization: 'ID_TOKEN' }) }),
  );
});

test('authFetch keeps caller headers and options', async () => {
  globalThis.fetch = vi.fn(async () => ({ ok: true }));
  await authFetch('', 'getfacelivenesssessionresults', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}',
  });
  const [, options] = fetch.mock.calls[0];
  expect(options.method).toBe('POST');
  expect(options.headers['Content-Type']).toBe('application/json');
  expect(options.headers.Authorization).toBe('ID_TOKEN');
});
