import { api, STRATEGY_NAMES } from '../api.js';
import { lineChart } from '../charts.js';

const COLORS = { weighted_risk: '#38bdf8', centrality: '#8b5cf6', popularity: '#f59e0b', random: '#8fa0c8' };
const pct = v => `${+(v * 100).toFixed(1)}%`;
const name = s => STRATEGY_NAMES[s] ?? s;

export async function render(root) {
  const { compare: d } = await api.overview();
  const budgets = [...new Set(d.curves.flatMap(c => c.points.map(p => p.budget)))].sort((a, b) => a - b);
  const series = d.curves.map(c => ({
    name: name(c.strategy), color: COLORS[c.strategy] ?? '#fff', points: c.points.map(p => [p.budget, p.protection]),
  }));

  function draw(budget) {
    const ranked = d.curves.map(c => ({ s: c.strategy, pt: c.points.find(p => p.budget === budget) }))
      .filter(x => x.pt).sort((a, b) => b.pt.protection - a.pt.protection);
    const best = ranked[0], worst = ranked.at(-1);
    root.querySelector('#rank').innerHTML = ranked.map((r, i) => `
      <div class="rank ${i === 0 ? 'win' : ''}"><em>#${i + 1}${i === 0 ? ' · meilleure' : ''}</em>
        <strong style="color:${COLORS[r.s]}">${pct(r.pt.protection)}</strong>
        <b>${name(r.s)}</b><small>IC 95 % : ${pct(r.pt.ci_low)} - ${pct(r.pt.ci_high)}</small></div>`).join('');
    root.querySelector('#insight').innerHTML = `À budget égal (${pct(budget)}), <b>${name(best.s)}</b> protège
      ${pct(best.pt.protection)} de l'écosystème, contre ${pct(worst.pt.protection)} pour <b>${name(worst.s)}</b>.`;
  }

  root.innerHTML = `
  <div class="controls"><label>Budget d'audit<select id="bud">${budgets.map(b =>
    `<option value="${b}">${pct(b)}</option>`).join('')}</select></label>
    <span class="muted">p = ${d.p} · ${d.runs} simulations · seed ${d.seed}</span></div>
  <div class="rankgrid" id="rank"></div>
  <div class="insight" id="insight"></div>
  <div class="chart-box"><div class="legend" style="margin:0 0 8px">${series.map(s =>
    `<span><i class="dot" style="background:${s.color}"></i>${s.name}</span>`).join('')}</div>
    ${lineChart(series)}</div>`;

  const sel = root.querySelector('#bud');
  sel.value = String(budgets.at(-1));
  draw(budgets.at(-1));
  sel.onchange = () => draw(Number(sel.value));
}
