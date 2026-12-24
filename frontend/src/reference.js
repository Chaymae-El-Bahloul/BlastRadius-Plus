// Panneau des résultats de référence (fichiers officiels de results/, 500 répétitions).
import { STRATEGY_NAMES } from './api.js';

const ORDER = ['weighted_risk', 'centrality', 'popularity', 'random'];
const f = v => `${(v * 100).toFixed(1).replace('.', ',')} %`;
const ci = c => `${f(c.mean)} <small>[${(c.ci_low * 100).toFixed(1).replace('.', ',')} ; ${(c.ci_high * 100).toFixed(1).replace('.', ',')}]</small>`;

export function referencePanel(r) {
  if (!r) return '';
  return `<section class="panel reference">
    <div class="ph"><h3>Résultats de référence · budget 5 %</h3><small>p = ${String(r.p).replace('.', ',')} · ${r.runs} répétitions · graine ${r.seed}</small></div>
    <div class="scroll"><table>
      <thead><tr><th>Stratégie</th><th>En aval (formule du projet)</th><th>En aval, sensibilité α = ${String(r.sensitivity.alpha).replace('.', ',')} [IC 95 %]</th><th>Totale, origine comprise [IC 95 %]</th></tr></thead>
      <tbody>${ORDER.map(s => `<tr><td><b>${STRATEGY_NAMES[s]}</b></td><td>${f(r.downstream[s]['0.05'])}</td>
        <td>${ci(r.sensitivity.rows[s]['0.05'])}</td><td>${ci(r.total[s]['0.05'])}</td></tr>`).join('')}</tbody>
    </table></div>
    <p class="muted">En aval = nœuds protégés après l'origine (mesure principale). Les intervalles des trois stratégies informées se chevauchent :
    aucune supériorité n'est démontrée. La colonne « en aval, formule du projet » n'a pas d'intervalle publié. La variante α ne change que la ligne « Risque pondéré ».
    Le total plus élevé du risque pondéré vient en partie de l'audit du nœud d'origine.</p>
  </section>`;
}
