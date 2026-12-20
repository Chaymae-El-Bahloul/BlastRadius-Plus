import demo from './demo.js';

const API = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';
let live = false;

// Essaie l'API FastAPI ; si elle ne repond pas, bascule sur les donnees de demo.
async function get(path, fallback) {
  try {
    const r = await fetch(API + path);
    if (!r.ok) throw new Error(r.status);
    live = true;
    return await r.json();
  } catch {
    live = false;
    return fallback();
  }
}

export const api = {
  overview: () => get('/api/overview', () => demo.overview()),
  simulate: (source) => get(`/api/simulate?source=${encodeURIComponent(source)}`, () => demo.simulate(source)),
  compare: () => get('/api/compare', () => demo.compare()),
  isLive: () => live,
};

export async function ping() {
  const t = performance.now();
  try {
    await fetch(API + '/api/health');
    return Math.round(performance.now() - t) + ' ms';
  } catch {
    return 'hors ligne';
  }
}
