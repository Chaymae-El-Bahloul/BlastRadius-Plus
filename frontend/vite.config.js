import { defineConfig } from "vite";
// /api/* est redirigé vers FastAPI (uvicorn ... --port 8000) : pas de problème CORS en dev
export default defineConfig({ server: { proxy: { "/api": "http://localhost:8000" } } });
