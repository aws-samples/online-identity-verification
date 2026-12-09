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

test('offers account creation with email as the user name', async () => {
  render(<App />);
  await screen.findByRole('button', { name: /sign in/i });
  expect(screen.getByRole('tab', { name: /create account/i })).toBeInTheDocument();
  expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
});
