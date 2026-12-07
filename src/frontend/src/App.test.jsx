import { render, screen } from '@testing-library/react';
import { vi } from 'vitest';
import App from './App';

test('asks the user to sign in before calling the API', async () => {
  globalThis.fetch = vi.fn(() => new Promise(() => {}));
  render(<App />);
  expect(await screen.findByRole('button', { name: /sign in/i })).toBeInTheDocument();
  expect(fetch).not.toHaveBeenCalledWith(expect.stringContaining('createfacelivenesssession'), expect.anything());
  expect(fetch).not.toHaveBeenCalledWith(expect.stringContaining('createfacelivenesssession'));
});

test('does not offer self sign-up', async () => {
  render(<App />);
  await screen.findByRole('button', { name: /sign in/i });
  expect(screen.queryByRole('tab', { name: /create account/i })).not.toBeInTheDocument();
});
