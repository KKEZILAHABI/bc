/// <reference types="vitest/config" />
import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

// The dashboard always calls /api/v1/... on its own origin.
//  - npm run dev       -> forwards /api to the FastAPI service (default http://localhost:8000)
//  - npm run dev:mock  -> forwards /api to the Prism mock (http://localhost:4010)
//  - Docker            -> nginx forwards /api to the api service (see nginx.conf)
export default defineConfig(({ mode }) => {
  const env = { ...loadEnv(mode, process.cwd(), ''), ...process.env };
  const target = env.VITE_API_TARGET ?? 'http://localhost:8000';
  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: { '/api': { target, changeOrigin: true } },
    },
    test: {
      environment: 'jsdom',
      globals: true,
      setupFiles: ['./src/test/setup.ts'],
    },
  };
});
