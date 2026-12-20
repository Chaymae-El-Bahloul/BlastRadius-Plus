// Données de démonstration (16 paquets npm, 18 dépendances) + simulation Monte Carlo
export const NODES = [
  ["ms", .67], ["flatmap-stream", .65], ["debug", .60], ["event-stream", .51], ["lodash", .50],
  ["ua-parser-js", .40], ["colors", .35], ["minimist", .30], ["request", .28], ["moment", .25],
  ["chalk", .22], ["axios", .20], ["webpack", .18], ["express", .15], ["mocha", .12], ["jest", .10],
].map(([id, risk]) => ({ id, risk }));

// [A, B] = A dépend de B
export const EDGES = [
  ["debug", "ms"], ["mocha", "ms"], ["webpack", "ms"], ["event-stream", "flatmap-stream"],
  ["express", "debug"], ["mocha", "debug"], ["axios", "debug"], ["jest", "event-stream"],
  ["webpack", "lodash"], ["request", "lodash"], ["axios", "ua-parser-js"], ["jest", "ua-parser-js"],
  ["jest", "colors"], ["mocha", "colors"], ["webpack", "minimist"], ["request", "minimist"],
  ["jest", "chalk"], ["webpack", "moment"],
];

export const byId = Object.fromEntries(NODES.map((n) => [n.id, n]));
export const dependentsOf = {}, dependenciesOf = {};
NODES.forEach((n) => { dependentsOf[n.id] = []; dependenciesOf[n.id] = []; });
EDGES.forEach(([s, t]) => { dependentsOf[t].push(s); dependenciesOf[s].push(t); });
export const nDependents = (id) => dependentsOf[id].length;
export const pct = (r) => Math.round(r * 100);
export const isCritical = (r) => r >= 0.6;

export const STRATEGIES = {
  random: "Aléatoire",
  degree: "Plus de dépendants",
  risk: "Risque brut",
  weighted: "Risque pondéré",
};

export const weightedScore = (n) => n.risk * (1 + nDependents(n.id));

export function pick(strategy, k) {
  if (strategy === "random") return [...NODES].sort(() => Math.random() - 0.5).slice(0, k).map((n) => n.id);
  const score = { degree: (n) => nDependents(n.id), risk: (n) => n.risk, weighted: weightedScore }[strategy];
  return [...NODES].sort((a, b) => score(b) - score(a)).slice(0, k).map((n) => n.id);
}

const prob = (id) => Math.min(0.95, 0.3 + byId[id].risk * 0.9);
const WAVES = 8;

function once(patient, audited) {
  const comp = new Set([patient]);
  let frontier = [patient];
  const curve = [1];
  for (let w = 0; w < WAVES; w++) {
    const next = [];
    for (const u of frontier)
      for (const v of dependentsOf[u]) {
        if (comp.has(v) || audited.has(v)) continue;
        if (Math.random() < prob(v)) { comp.add(v); next.push(v); }
      }
    frontier = next;
    curve.push(comp.size);
  }
  return { comp, curve };
}

export function monteCarlo({ patient = "ms", strategy = "weighted", budget = 3, runs = 400 } = {}) {
  const fixed = strategy === "random" ? null : new Set(pick(strategy, budget));
  const hit = Object.fromEntries(NODES.map((n) => [n.id, 0]));
  const curve = Array(WAVES + 1).fill(0);
  let total = 0;
  for (let r = 0; r < runs; r++) {
    const audited = fixed ?? new Set(pick("random", budget));
    const { comp, curve: c } = once(patient, audited);
    comp.forEach((id) => hit[id]++);
    total += comp.size;
    c.forEach((v, i) => (curve[i] += v));
  }
  const mean = total / runs;
  return {
    mean,
    prob: Object.fromEntries(Object.entries(hit).map(([k, v]) => [k, v / runs])),
    curve: curve.map((v) => v / runs),
    audited: fixed ? [...fixed] : [],
    protection: Math.max(0, 100 * (1 - (mean - 1) / (NODES.length - 1))),
  };
}
