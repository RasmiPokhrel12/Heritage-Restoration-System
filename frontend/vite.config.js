import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const backend = process.env.VITE_BACKEND || 'http://127.0.0.1:8000';

// In development the dev server forwards API + image requests to FastAPI,
// so the browser sees one origin (no CORS headaches, WebGL textures just work).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': backend, '/media': backend },
  },
  preview: {
    port: 4173,
    proxy: { '/api': backend, '/media': backend },
  },
  build: { chunkSizeWarningLimit: 1200 },
});
