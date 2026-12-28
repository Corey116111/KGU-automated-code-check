import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '^/api/(auth|users|groups|directory|disciplines|teacher-groups)(/|[?]|$)': 'http://127.0.0.1:8002',
      '/api/submissions': 'http://127.0.0.1:8001',
      '/api': 'http://127.0.0.1:8000',
    },
  },
});
