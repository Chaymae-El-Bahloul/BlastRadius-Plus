import { NODES, nDependents, dependenciesOf, pct, isCritical } from "../data.js";
import { riskColor, riskLabel } from "../graphview.js";

export async function render(root) {
  const list = [...NODES].sort((a, b) => b.risk - a.risk);
  const crit = list.filter((n) => isCritical(n.risk)).length;
  const high = list.filter((n) => n.risk >= 0.45 && !isCritical(n.risk)).length;
  root.innerHTML = `
  <section class="panel">
    <div class="ph"><div><h3>Risques et vulnérabilités</h3><small>Classement des paquets et alertes en cours</small></div></div>
    <div class="cards">
      <div class="card"><span>Critiques</span><b style="color:#f87171">${crit}</b></div>
      <div class="card"><span>Élevées</span><b style="color:#a78bfa">${high}</b></div>
      <div class="card"><span>Total alertes</span><b>${crit + high}</b></div>
      <div class="card"><span>Paquets analysés</span><b>${NODES.length}</b></div>
    </div>
    <table><thead><tr><th>#</th><th>Paquet</th><th style="width:30%">Score de risque</th><th>Niveau</th><th>Dépendants</th><th>Dépendances</th></tr></thead>
    <tbody>${list.map((n, i) => `<tr class="clickable" onclick="location.hash='search'">
      <td>${i + 1}</td><td><b>${n.id}</b></td>
      <td><div style="display:flex;gap:10px;align-items:center"><div class="track" style="flex:1"><div style="width:${pct(n.risk)}%;background:${riskColor(n.risk)}"></div></div><span>${pct(n.risk)}%</span></div></td>
      <td><span class="badge" style="--c:${riskColor(n.risk)}">${isCritical(n.risk) ? "Critique" : riskLabel(n.risk)}</span></td>
      <td>${nDependents(n.id)}</td><td>${dependenciesOf[n.id].length}</td></tr>`).join("")}</tbody></table>
  </section>`;
}
