import { defineConfig } from 'vite';

// Les appels /api/... du frontend sont redirigés vers le backend FastAPI.
// Lance le backend avec :  uvicorn blastradius.api.main:app --reload --app-dir src --port 8001
export default defineConfig({
  server: {
    proxy: {
      '/api': { target: 'http://127.0.0.1:8001', changeOrigin: true },
    },
  },
});
