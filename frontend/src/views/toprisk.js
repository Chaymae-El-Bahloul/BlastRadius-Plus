import { api } from '../api.js';
import { riskColor, riskLabel } from '../graphview.js';

const pct = v => (v == null ? '-' : `${Math.round(v * 100)}%`);

export async function render(root) {
  const ov = await api.overview();
  const rows = [...ov.top].sort((a, b) => b.risk_score - a.risk_score);
  root.innerHTML = `
  <table>
    <thead><tr><th>#</th><th>Paquet</th><th>Score de risque</th><th>Niveau</th><th>Vulnérabilité</th><th>Sécurité</th><th>Dép. directs</th><th>Dép. transitifs</th></tr></thead>
    <tbody>${rows.map((p, i) => `
      <tr><td>${i + 1}</td><td><b>${p.name}</b></td>
        <td style="min-width:150px"><div class="track"><div style="width:${p.risk_score * 100}%;background:${riskColor(p.risk_score)}"></div></div><small class="muted">${pct(p.risk_score)}</small></td>
        <td><span class="badge" style="--c:${riskColor(p.risk_score)}">${riskLabel(p.risk_score)}</span></td>
        <td>${pct(p.vulnerability)}</td><td>${pct(p.security)}</td>
        <td>${p.dependents_direct ?? '-'}</td><td>${p.dependents_transitive ?? '-'}</td></tr>`).join('')}
    </tbody>
  </table>`;
}
