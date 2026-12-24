import { api, esc } from '../api.js';
import { riskColor, riskLabel } from '../graphview.js';

const pct = v => (v == null ? '-' : `${Math.round(v * 100)}%`);

export async function render(root) {
  const ov = await api.overview();
  if (!ov.top.length) {
    root.innerHTML = '<div class="error"><b>Classement détaillé indisponible sans les fichiers Parquet.</b><br>Relancez l\'API avec <code>BLASTRADIUS_DATA</code>.</div>';
    return;
  }
  const advisory = v => (v == null ? '-' : ov.mode === 'demo' ? pct(v) : v ? 'oui' : 'non');
  const rows = [...ov.top].sort((a, b) => b.risk_score - a.risk_score);
  root.innerHTML = `
  <p class="muted">La centralité mesure la position d'un nœud dans le graphe (PageRank / PageRank maximal). Ce n'est ni une probabilité de faille ni la formule de la stratégie « risque pondéré ».</p>
  <div class="scroll"><table>
    <thead><tr><th>#</th><th>Nœud</th><th>PageRank relatif</th><th>Centralité</th><th>Avis connu</th><th>Dép. directs</th><th>Dép. transitifs</th></tr></thead>
    <tbody>${rows.map((p, i) => `
      <tr><td>${i + 1}</td><td><b>${esc(p.name)}</b></td>
        <td style="min-width:150px"><div class="track"><div style="width:${p.risk_score * 100}%;background:${riskColor(p.risk_score)}"></div></div><small class="muted">${pct(p.risk_score)}</small></td>
        <td><span class="badge" style="--c:${riskColor(p.risk_score)}">${riskLabel(p.risk_score)}</span></td>
        <td>${advisory(p.vulnerability)}</td>
        <td>${p.dependents_direct ?? '-'}</td><td>${p.dependents_transitive ?? '-'}</td></tr>`).join('')}
    </tbody>
  </table></div>`;
}
