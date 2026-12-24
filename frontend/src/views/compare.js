import { api, STRATEGY_NAMES } from '../api.js';
import { lineChart } from '../charts.js';
import { referencePanel } from '../reference.js';

const COLORS = { weighted_risk: '#38bdf8', centrality: '#8b5cf6', popularity: '#f59e0b', random: '#8fa0c8' };
const pct = v => `${+(v * 100).toFixed(1)}%`;
const name = s => STRATEGY_NAMES[s] ?? s;
// Intervalle [0 ; 100 %] : la simulation n'apporte aucune information
const void_ = p => p.ci_low <= 0 && p.ci_high >= 1;

export async function render(root) {
  const { compare: d, reference, mode } = await api.overview();
  const ref = mode === 'demo' ? '' : referencePanel(reference);
  if (!d) {
    root.innerHTML = `${ref}<div class="error">Comparaison en direct indisponible sans les fichiers Parquet.</div>`;
    return;
  }
  const budgets = [...new Set(d.curves.flatMap(c => c.points.map(p => p.budget)))].sort((a, b) => a - b);
  const series = d.curves.map(c => ({
    name: name(c.strategy), color: COLORS[c.strategy] ?? '#fff', points: c.points.map(p => [p.budget, p.protection]),
  }));

  function draw(budget) {
    const ranked = d.curves.map(c => ({ s: c.strategy, pt: c.points.find(p => p.budget === budget) }))
      .filter(x => x.pt).sort((a, b) => b.pt.protection - a.pt.protection);
    const [best, second] = ranked;
    // Un gagnant n'est désigné que si son intervalle ne recouvre pas celui du suivant
    const clear = second && best.pt.ci_low > second.pt.ci_high;
    root.querySelector('#rank').innerHTML = ranked.map((r, i) => `
      <div class="rank ${i === 0 && clear ? 'win' : ''}"><em>${i === 0 && clear ? 'en tête' : 'estimation'}</em>
        <strong style="color:${COLORS[r.s]}">${void_(r.pt) ? 'n.d.' : pct(r.pt.protection)}</strong>
        <b>${name(r.s)}</b><small>${void_(r.pt) ? 'non mesurable ici' : `IC 95 % : ${pct(r.pt.ci_low)} - ${pct(r.pt.ci_high)}`}</small></div>`).join('');
    const wide = ranked.some(r => r.pt.ci_high - r.pt.ci_low > 0.5);
    root.querySelector('#insight').innerHTML = (wide ? `<b>Estimation très incertaine</b> : ${d.runs} répétitions donnent trop peu de propagations pour mesurer la protection. ` : '') + (clear
      ? `Dans ce calcul (budget ${pct(budget)}), l'intervalle de <b>${name(best.s)}</b> est au-dessus de tous les autres.`
      : `Dans ce calcul (budget ${pct(budget)}), les intervalles des premières stratégies se chevauchent : <b>pas de gagnant démontré</b>.`);
  }

  const nothing = d.curves.every(c => c.points.every(void_));
  root.innerHTML = `${ref}
  <h3 class="section">${mode === 'demo' ? 'Démonstration (données fictives)' : 'Calcul en direct, protection en aval'}</h3>
  <div class="controls"><label>Budget d'audit<select id="bud">${budgets.map(b =>
    `<option value="${b}">${pct(b)}</option>`).join('')}</select></label>
    <span class="muted">p = ${d.p} · ${d.runs} répétitions · graine ${d.seed}${mode === 'demo' ? '' : ' · indicatif, distinct des résultats de référence'}</span></div>
  <div class="rankgrid" id="rank"></div>
  <div class="insight" id="insight"></div>
  <div class="chart-box" ${nothing ? 'hidden' : ''}><div class="legend" style="margin:0 0 8px">${series.map(s =>
    `<span><i class="dot" style="background:${s.color}"></i>${s.name}</span>`).join('')}</div>
    ${lineChart(series)}</div>`;

  const sel = root.querySelector('#bud');
  sel.value = String(budgets.at(-1));
  draw(budgets.at(-1));
  sel.onchange = () => draw(Number(sel.value));
}
