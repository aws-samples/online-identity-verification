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
    // Dummy Cognito settings so Amplify loads the auth configuration in tests.
    env: {
      REACT_APP_REGION: 'us-east-1',
      REACT_APP_USERPOOL_ID: 'us-east-1_TESTPOOL',
      REACT_APP_WEBCLIENT_ID: 'testclientid',
      REACT_APP_IDENTITYPOOL_ID: 'us-east-1:00000000-0000-0000-0000-000000000000',
    },
  },
});
