import { api, STRATEGY_NAMES } from '../api.js';
import { mount, COLORS } from '../graphview.js';
import { buildGraph } from '../graphutil.js';

const pct = v => `${Math.round(v * 100)}%`;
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
  const budgets = [...new Set(ov.compare.curves.flatMap(c => c.points.map(p => p.budget)))].sort((a, b) => a - b);
  root.innerHTML = `
  <div class="controls">
    <label>Paquet compromis<select id="src">${[...ov.packages].sort((a, b) => b.dependents - a.dependents)
      .map(p => `<option value="${p.id}">${p.name}</option>`).join('')}</select></label>
    <label>Stratégie d'audit<select id="strat">${ov.compare.curves
      .map(c => `<option value="${c.strategy}">${STRATEGY_NAMES[c.strategy] ?? c.strategy}</option>`).join('')}</select></label>
    <label>Budget<select id="bud">${budgets.map(b => `<option value="${b}">${pct(b)}</option>`).join('')}</select></label>
    <button id="run">Lancer la simulation</button>
  </div>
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

  root.querySelector('#run').onclick = () => {
    timers.forEach(clearTimeout);
    timers = [];
    const origin = root.querySelector('#src').value;
    const strat = root.querySelector('#strat').value;
    const budget = Number(root.querySelector('#bud').value);
    const audited = auditSet(ov, strat, budget, origin);
    const without = cascade(ov, origin, new Set());
    const withA = cascade(ov, origin, audited);
    const nWithout = without.seen.size - 1, nWith = withA.seen.size - 1;
    const local = nWithout ? (nWithout - nWith) / nWithout : 0;
    const curve = ov.compare.curves.find(c => c.strategy === strat);
    const mc = curve?.points.find(p => p.budget === budget)?.protection;

    root.querySelector('#cards').innerHTML = `
      <div class="card"><span>Compromis sans audit</span><b>${nWithout} / ${ov.packages.length - 1}</b></div>
      <div class="card"><span>Compromis avec audit</span><b id="live">0 / ${ov.packages.length - 1}</b></div>
      <div class="card"><span>Protection (cette origine)</span><b>${pct(local)}</b></div>
      <div class="card"><span>Protection moyenne (Monte Carlo)</span><b>${mc == null ? '-' : pct(mc)}</b></div>
      <div class="card wide"><span>Paquets audités</span><b style="font-size:1.05rem">${[...audited].join(', ') || 'aucun'}</b></div>`;

    const hit = new Set();
    paint(origin, audited, hit);
    withA.steps.forEach((ids, i) => timers.push(setTimeout(() => {
      ids.forEach(x => hit.add(x));
      paint(origin, audited, hit);
      const live = root.querySelector('#live');
      if (live) live.textContent = `${hit.size} / ${ov.packages.length - 1}`;
    }, 700 * (i + 1))));
  };

  root.querySelector('#run').click();
  return () => { timers.forEach(clearTimeout); sigma.kill(); };
}
