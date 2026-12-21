import { api } from '../api.js';
import { areaChart } from '../charts.js';

export async function render(root) {
  const { patch } = await api.overview();
  const r = patch.raw;
  root.innerHTML = `
  <div class="cards">
    <div class="card"><span>Paquet corrigé</span><b>${r.package}</b></div>
    <div class="card"><span>Adoptants</span><b>${r.n_adopters}</b></div>
    <div class="card"><span>Délai médian (50 %)</span><b>${r.median_delay ?? '-'} pas</b></div>
    <div class="card"><span>Délai P90 (90 %)</span><b>${r.p90_delay ?? '-'} pas</b></div>
    <div class="card"><span>Probabilité d'adoption q</span><b>${r.q}</b></div>
  </div>
  <div class="chart-box"><div class="ph"><h3>Part des dépendants protégée</h3>
    <div class="tags"><em>seed ${r.seed}</em><em>délais : ${r.delays.join(', ')}</em></div></div>
    ${areaChart(patch.curve, 900, 280)}</div>`;
}
