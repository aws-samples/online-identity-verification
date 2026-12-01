import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  // Keep the REACT_APP_ prefix so the Amplify environment variables set by
  // infra/frontend/topology.py continue to work without changes.
  envPrefix: 'REACT_APP_',
  server: {
    port: 3000,
  },
  build: {
    // amplify.yml publishes the /build directory.
    outDir: 'build',
  },
  test: {
    environment: 'jsdom',
    setupFiles: './src/setupTests.js',
    globals: true,
  },
});
