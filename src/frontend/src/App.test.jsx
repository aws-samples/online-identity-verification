import { render, screen } from '@testing-library/react';
import { vi } from 'vitest';
import App from './App';

test('renders the app shell while the liveness session is created', async () => {
  globalThis.fetch = vi.fn(() => new Promise(() => {}));
  render(<App />);
  expect(fetch).toHaveBeenCalledWith(expect.stringContaining('createfacelivenesssession'));
  expect(document.body).not.toBeEmptyDOMElement();
});
