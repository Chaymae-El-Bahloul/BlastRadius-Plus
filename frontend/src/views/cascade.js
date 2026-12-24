import { api, DEMO, STRATEGY_NAMES } from '../api.js';
import { mount, COLORS } from '../graphview.js';
import { buildGraph } from '../graphutil.js';

const pct = v => `${+(v * 100).toFixed(1)}%`;
const hash = s => [...s].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 9973, 7);

function auditSet(ov, strat, budget, origin) {
  const n = Math.ceil(budget * ov.packages.length);
  const list = ov.packages.filter(p => p.id !== origin);
  if (strat === 'weighted_risk') list.sort((a, b) => b.risk - a.risk);
  else if (strat === 'centrality') list.sort((a, b) => b.dependents - a.dependents);
  else if (strat === 'popularity') list.sort((a, b) => b.direct - a.direct);
  else list.sort((a, b) => hash(a.id) - hash(b.id));
  return new Set(list.slice(0, n).map(p => p.id));
}

// Propagation : un paquet dependant d'un paquet compromis est compromis, sauf s'il est audite
function cascade(ov, origin, audited) {
  const dependents = {};
  ov.links.forEach(l => { (dependents[l.target] ??= []).push(l.source); });
  const seen = new Set([origin]);
  const steps = [];
  let frontier = [origin];
  while (frontier.length) {
    const next = [];
    frontier.forEach(n => (dependents[n] ?? []).forEach(d => {
      if (!seen.has(d) && !audited.has(d)) { seen.add(d); next.push(d); }
    }));
    if (next.length) steps.push(next);
    frontier = next;
  }
  return { seen, steps };
}

export async function render(root) {
  const ov = await api.overview();
  if (!ov.compare) {
    root.innerHTML = '<div class="error"><b>Simulation indisponible sans les fichiers Parquet.</b><br>Relancez l\'API avec <code>BLASTRADIUS_DATA</code>.</div>';
    return;
  }
  const budgets = [...new Set(ov.compare.curves.flatMap(c => c.points.map(p => p.budget)))].sort((a, b) => a - b);
  root.innerHTML = `
  <div class="controls">
    <label>Nœud compromis<select id="src">${[...ov.packages].sort((a, b) => b.dependents - a.dependents)
      .map(p => `<option value="${p.id}">${p.name}</option>`).join('')}</select></label>
    <label>Stratégie d'audit<select id="strat">${ov.compare.curves
      .map(c => `<option value="${c.strategy}">${STRATEGY_NAMES[c.strategy] ?? c.strategy}</option>`).join('')}</select></label>
    <label>Budget<select id="bud">${budgets.map(b => `<option value="${b}">${pct(b)}</option>`).join('')}</select></label>
    <button id="run">Lancer la simulation</button>
  </div>
  <p class="muted" id="note"></p>
  <div class="cards" id="cards"></div>
  <div class="panel"><div class="graph" id="g" style="height:420px"></div>
    <div class="legend">
      <span><i class="dot" style="background:${COLORS.healthy}"></i>Sain</span>
      <span><i class="dot" style="background:${COLORS.compromised}"></i>Compromis</span>
      <span><i class="dot" style="background:${COLORS.audited}"></i>Audité</span>
      <span><i class="dot" style="background:${COLORS.center}"></i>Origine</span></div></div>`;

  const graph = buildGraph(ov, () => COLORS.healthy);
  const sigma = mount(root.querySelector('#g'), graph);
  let timers = [];
  const paint = (origin, audited, hit) => {
    sigma.setSetting('nodeReducer', (id, a) => {
      if (id === origin) return { ...a, color: COLORS.center, zIndex: 3 };
      if (hit.has(id)) return { ...a, color: COLORS.compromised, zIndex: 2 };
      if (audited.has(id)) return { ...a, color: COLORS.audited };
      return a;
    });
    sigma.refresh();
  };

  root.querySelector('#note').textContent = DEMO
    ? 'Démonstration : données fictives, cascade calculée dans le navigateur.'
    : `Calcul en direct : p = ${ov.compare.p}, ${ov.compare.runs} répétitions, origine choisie. Ce n\'est pas le résultat de référence (500 répétitions). Le graphe ne montre qu\'une partie des nœuds.`;
  const names = Object.fromEntries(ov.packages.map(p => [p.id, p.name]));
  const name = id => names[id] ?? id.replace(/^npm:/, '');
  const card = (label, value, extra = '') => `<div class="card ${extra}"><span>${label}</span><b>${value}</b></div>`;

  // Demonstration seulement : sans API
  function local(origin, strategy, budget) {
    const audited = auditSet(ov, strategy, budget, origin);
    const without = cascade(ov, origin, new Set());
    const withA = cascade(ov, origin, audited);
    const n0 = without.seen.size - 1, n1 = withA.seen.size - 1;
    return { audited: [...audited], mean_compromised_without_audit: n0, mean_compromised_with_audit: n1,
      protection: n0 ? (n0 - n1) / n0 : 0, timeline: withA.steps };
  }

  let run = 0;
  root.querySelector('#run').onclick = async () => {
    const current = ++run;
    timers.forEach(clearTimeout);
    timers = [];
    const origin = root.querySelector('#src').value;
    const strategy = root.querySelector('#strat').value;
    const budget = Number(root.querySelector('#bud').value);
    const cards = root.querySelector('#cards');
    cards.innerHTML = card('Simulation', 'en cours...');
    let r;
    try {
      r = DEMO ? local(origin, strategy, budget)
        : await api.simulate({ strategy, budget, p: ov.compare.p, seed: ov.compare.seed, runs: ov.compare.runs, origin });
    } catch (err) {
      if (current === run) cards.innerHTML = card('Simulation impossible', `erreur ${Number(err.message) || 'réseau'}`, 'wide');
      return;
    }
    if (current !== run) return;
    const audited = new Set(r.audited);
    const shown = r.audited.slice(0, 20).map(name).join(', ') + (r.audited.length > 20 ? ', ...' : '');
    cards.innerHTML =
      card('Compromis sans audit (moyenne)', +r.mean_compromised_without_audit.toFixed(2)) +
      card('Compromis avec audit (moyenne)', +r.mean_compromised_with_audit.toFixed(2)) +
      card('Protection (cette origine)', pct(r.protection)) +
      card(`Nœuds audités (${r.audited.length})`, shown || 'aucun', 'wide');

    const hit = new Set();
    paint(origin, audited, hit);
    r.timeline.forEach((ids, i) => timers.push(setTimeout(() => {
      ids.forEach(x => hit.add(x));
      paint(origin, audited, hit);
    }, 700 * (i + 1))));
  };

  root.querySelector('#run').click();
  return () => { timers.forEach(clearTimeout); sigma.kill(); };
}
