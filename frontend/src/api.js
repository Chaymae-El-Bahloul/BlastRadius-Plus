import { HIGH } from './graphview.js';

// API de Samah si elle repond, sinon JSON statiques de /public/data
// Chemins relatifs : vite.config.js les redirige vers le backend (port 8001)
const API = import.meta.env.VITE_API_URL ?? '';

// Vrais endpoints du backend (verifier sur http://127.0.0.1:8001/docs)
const ENDPOINTS = {
  graph: '/api/graph',
  topRisk: '/api/top-risk?limit=5',
  compare: '/api/strategies/compare?p=0.3&seed=42&runs=30',
  patch: '/api/patch-diffusion?package=npm%3Alodash&q=0.3&seed=42',
  vulns: '/api/vulnerabilities?limit=5',
  pkg: id => `/api/packages/${encodeURIComponent(id)}`,
};
const STATIC = {
  graph: '/data/graph.json', topRisk: '/data/top_risk.json', compare: '/data/compare.json',
  patch: '/data/patch_diffusion.json', vulns: '/data/vulnerabilities.json', audit: '/data/simulate_response.json',
};

export const STRATEGY_NAMES = {
  weighted_risk: 'Risque pondéré', centrality: 'Centralité', popularity: 'Popularité', random: 'Aléatoire',
};

async function fetchJson(url, ms = 2500) {
  const c = new AbortController();
  const t = setTimeout(() => c.abort(), ms);
  try {
    const r = await fetch(url, { signal: c.signal });
    if (!r.ok) throw new Error(r.status);
    return await r.json();
  } finally { clearTimeout(t); }
}

async function load(key, valid) {
  try {
    const d = await fetchJson(API + ENDPOINTS[key]);
    if (!valid(d)) throw new Error('format inattendu');
    return d;
  } catch {
    return fetchJson(STATIC[key]);
  }
}

// Accepte plusieurs noms de champs et une severite texte ou numerique (CVSS)
function normVuln(a) {
  const sev = typeof a.severity === 'number'
    ? (a.severity >= 8 ? 'Critique' : a.severity >= 5 ? 'Élevée' : 'Moyenne')
    : ({ critical: 'Critique', high: 'Élevée', medium: 'Moyenne', low: 'Faible' }[String(a.severity).toLowerCase()] ?? a.severity);
  return {
    pkg: String(a.pkg ?? a.package ?? a.package_id ?? a.name ?? '?').replace(/^npm:/, ''),
    cve: a.cve ?? a.vuln_id ?? a.id ?? '?',
    severity: sev, fix: a.fix ?? a.fixed_version ?? '-',
  };
}

let cache = null;

async function build() {
  const [graph, top, cmp, patch, vulns] = await Promise.all([
    load('graph', d => Array.isArray(d?.nodes) && Array.isArray(d?.edges)),
    load('topRisk', d => Array.isArray(d)),
    load('compare', d => Array.isArray(d?.curves)),
    load('patch', d => Array.isArray(d?.delays)),
    load('vulns', d => Array.isArray(d)),
  ]);

  const packages = graph.nodes.map(n => ({
    id: n.id, name: n.name, risk: n.risk_score, dependents: n.dependents_transitive,
  }));
  const links = graph.edges.map(e => ({ source: e.source, target: e.target }));

  const direct = {};
  links.forEach(l => { direct[l.target] = (direct[l.target] ?? 0) + 1; });
  packages.forEach(p => { p.direct = direct[p.id] ?? 0; });

  const weighted = cmp.curves.find(c => c.strategy === 'weighted_risk') ?? cmp.curves[0];
  const protection = Math.round(weighted.points.at(-1).protection * 100);

  // Courbe de diffusion : part des adoptants ayant applique le correctif au pas t
  const maxT = Math.ceil(patch.p90_delay) + 3;
  const curve = Array.from({ length: maxT + 1 }, (_, t) =>
    patch.delays.filter(d => d <= t).length / patch.n_adopters);

  return {
    packages, links, top, compare: cmp, vulns: vulns.map(normVuln), protection,
    strategy: STRATEGY_NAMES[weighted.strategy] ?? weighted.strategy,
    patch: { curve, steps_50: patch.median_delay, steps_90: patch.p90_delay, raw: patch },
  };
}

export const api = {
  overview: () => (cache ??= build()),
  audit: () => fetchJson(STATIC.audit),
  refresh() { cache = null; },
};

export async function getDependents(id) {
  const ov = await api.overview();
  const byId = Object.fromEntries(ov.packages.map(p => [p.id, p]));
  return ov.links.filter(l => l.target === id).map(l => byId[l.source]).filter(Boolean);
}

export async function getDependencies(id) {
  const ov = await api.overview();
  const byId = Object.fromEntries(ov.packages.map(p => [p.id, p]));
  return ov.links.filter(l => l.source === id).map(l => byId[l.target]).filter(Boolean);
}

// Detail d'un paquet : API / fichier package_<id>.json, sinon donnees du graphe
export async function getPackage(id) {
  let detail = null;
  try { detail = await fetchJson(API + ENDPOINTS.pkg(id)); } catch { /* suite */ }
  if (!detail) { try { detail = await fetchJson(`/data/package_${id}.json`); } catch { /* suite */ } }
  const ov = await api.overview();
  const base = ov.packages.find(p => p.id === id);
  const t = ov.top.find(p => p.id === id) ?? {};
  return {
    id, name: base?.name ?? id, risk_score: base?.risk ?? 0,
    dependents_direct: base?.direct ?? 0, dependents_transitive: base?.dependents ?? 0,
    vulnerability: t.vulnerability, security: t.security, vulnerabilities: [],
    ...(detail ?? {}),
  };
}

export const riskLevel = ratio => (ratio < 0.2 ? 'FAIBLE' : ratio < 0.5 ? 'MODÉRÉ' : 'ÉLEVÉ');
export const highCount = ov => ov.packages.filter(p => p.risk >= HIGH).length;
