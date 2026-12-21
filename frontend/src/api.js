import { HIGH } from './graphview.js';

// Par defaut : API reelle uniquement, toute erreur est affichee.
// Les JSON de /public/data ne servent qu'avec VITE_DEMO=1.
// Chemins relatifs : vite.config.js les redirige vers le backend (port 8001)
const API = import.meta.env.VITE_API_URL ?? '';
export const DEMO = import.meta.env.VITE_DEMO === '1';
const PATCH_PKG = import.meta.env.VITE_PATCH_PACKAGE ?? 'npm:lodash';

// Vrais endpoints du backend (verifier sur http://127.0.0.1:8001/docs)
const ENDPOINTS = {
  graph: '/api/graph',
  topRisk: '/api/top-risk?limit=5',
  compare: '/api/strategies/compare?p=0.3&seed=42&runs=30',
  patch: `/api/patch-diffusion?package=${encodeURIComponent(PATCH_PKG)}&q=0.3&seed=42`,
  vulns: '/api/vulnerabilities?limit=5',
  pkg: id => `/api/packages/${encodeURIComponent(id)}`,
};
const STATIC = {
  graph: '/data/graph.json', topRisk: '/data/top_risk.json', compare: '/data/compare.json',
  patch: '/data/patch_diffusion.json', vulns: '/data/vulnerabilities.json',
};

export const STRATEGY_NAMES = {
  weighted_risk: 'Risque pondéré', centrality: 'Centralité', popularity: 'Popularité', random: 'Aléatoire',
};

async function fetchJson(url, ms = 180000, options = {}) {
  const c = new AbortController();
  const t = setTimeout(() => c.abort(), ms);
  try {
    const r = await fetch(url, { ...options, signal: c.signal });
    if (!r.ok) throw new Error(r.status);
    return await r.json();
  } finally { clearTimeout(t); }
}

async function load(key, valid) {
  const url = DEMO ? STATIC[key] : API + ENDPOINTS[key];
  let d;
  try { d = await fetchJson(url); }
  catch (e) { throw new Error(`${url} : ${e.name === 'AbortError' ? 'délai dépassé' : e.message}`); }
  if (!valid(d)) throw new Error(`${url} : format inattendu`);
  return d;
}

// Accepte plusieurs noms de champs et une severite texte ou numerique (CVSS)
function normVuln(a) {
  const sev = a.severity == null ? 'Inconnue' : typeof a.severity === 'number'
    ? (a.severity >= 9 ? 'Critique' : a.severity >= 7 ? 'Élevée' : a.severity >= 4 ? 'Moyenne' : 'Faible')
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
  const known = patch.delays.filter(d => d != null);
  const maxT = Math.ceil(patch.p90_delay ?? Math.max(0, ...known)) + 3;
  const curve = Array.from({ length: maxT + 1 }, (_, t) =>
    patch.n_adopters ? known.filter(d => d <= t).length / patch.n_adopters : 0);

  return {
    packages, links, top, compare: cmp, vulns: vulns.map(normVuln), protection,
    strategy: STRATEGY_NAMES[weighted.strategy] ?? weighted.strategy,
    patch: { curve, steps_50: patch.median_delay, steps_90: patch.p90_delay, raw: patch },
  };
}

export const api = {
  overview: () => (cache ??= build().catch(e => { cache = null; throw e; })),
  simulate: body => fetchJson(`${API}/api/simulate`, 180000, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  }),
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

// Detail d'un paquet : API reelle ; en mode demo, package_<id>.json s'il existe
export async function getPackage(id) {
  let detail = null;
  if (DEMO) { try { detail = await fetchJson(`/data/package_${id}.json`); } catch { /* pas de fiche demo */ } }
  else detail = await fetchJson(API + ENDPOINTS.pkg(id));
  const ov = await api.overview();
  const base = ov.packages.find(p => p.id === id);
  const t = ov.top.find(p => p.id === id) ?? {};
  return {
    id, name: base?.name ?? id, risk_score: base?.risk ?? null,
    dependents_direct: base?.direct ?? null, dependents_transitive: base?.dependents ?? null,
    vulnerability: t.vulnerability, security: t.security, vulnerabilities: null,
    ...(detail ?? {}),
  };
}

export const riskLevel = ratio => (ratio < 0.2 ? 'FAIBLE' : ratio < 0.5 ? 'MODÉRÉ' : 'ÉLEVÉ');
export const highCount = ov => ov.packages.filter(p => p.risk >= HIGH).length;
