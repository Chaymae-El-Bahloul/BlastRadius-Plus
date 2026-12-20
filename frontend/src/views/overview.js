import { NODES, EDGES, nDependents, pct, isCritical, monteCarlo, pick, weightedScore, STRATEGIES } from "../data.js";
import { mountGraph, icon, riskColor, riskLabel } from "../graphview.js";
import { gauge, animateGauges, lineChart, legend } from "../ui.js";

export async function render(root) {
  const strategy = "weighted", budget = 3, patient = "ms";
  const sim = monteCarlo({ patient, strategy, budget, runs: 500 });
  const prot = Math.round(sim.protection);
  const audited = new Set(pick(strategy, budget));
  const label = prot >= 75 ? ["OPTIMALE", "ok"] : prot >= 50 ? ["MODÉRÉE", ""] : ["CRITIQUE", "ko"];
  const high = NODES.filter((n) => n.risk >= 0.45).length;
  const toAudit = [...NODES].sort((a, b) => weightedScore(b) - weightedScore(a)).slice(0, 6);
  const threats = [...NODES].sort((a, b) => b.risk - a.risk).slice(0, 5);

  root.innerHTML = `
  <div class="tri">
    <section class="panel">
      <div class="ph"><div><h3>Vue d'ensemble</h3><small>Protection et paquets à auditer</small></div></div>
      ${gauge(prot, "#38bdf8", `<div><small>PROTECTION</small><b>${prot}%</b><em class="${label[1]}">${label[0]}</em></div>`)}
      <div class="chips4">
        <div class="cs"><span class="ic">${icon("layers", 18)}</span><div><small>PAQUETS</small><b>${NODES.length}</b></div></div>
        <div class="cs"><span class="ic v">${icon("nodes", 18)}</span><div><small>LIENS</small><b>${EDGES.length}</b></div></div>
        <div class="cs"><span class="ic r">${icon("alert", 18)}</span><div><small>RISQUE ÉLEVÉ</small><b>${high}</b></div></div>
        <div class="cs"><span class="ic g">${icon("check", 18)}</span><div><small>STRATÉGIE</small><b class="sm">${STRATEGIES[strategy]}</b></div></div>
      </div>
      <div class="ph sub"><h3>Paquets à auditer</h3><a class="link" href="#toprisk">VOIR TOUT</a></div>
      ${toAudit.map((n) => `<div class="proc">
          <span class="ic ${isCritical(n.risk) ? "r" : "v"}">${icon("alert", 16)}</span>
          <div><b>${n.id}</b><small>${nDependents(n.id)} dépendants</small></div>
          <div class="track"><div style="width:${pct(n.risk)}%;background:${riskColor(n.risk)}"></div></div>
          <span>${pct(n.risk)}%</span></div>`).join("")}
    </section>

    <section class="panel">
      <div class="ph"><div><h3>Réseau des dépendances</h3><small>Graphe npm · nœuds colorés par risque</small></div>
        <div class="zoom"><button id="zi">+</button><button id="zo">−</button><button id="zr">⟲</button></div></div>
      <div class="graph" id="g"></div>
      ${legend([["#ef4444", "Risque élevé"], ["#8b5cf6", "Moyen"], ["#38bdf8", "Faible"], ["#3b82f6", "Audité"]])}
      <div class="statrow">
        <div class="cs" onclick="location.hash='search'"><span class="ic">${icon("layers", 18)}</span><div><small>PAQUETS</small><b>${NODES.length}</b></div></div>
        <div class="cs" onclick="location.hash='search'"><span class="ic v">${icon("nodes", 18)}</span><div><small>DÉPENDANCES</small><b>${EDGES.length}</b></div></div>
        <div class="cs" onclick="location.hash='cascade'"><span class="ic r">${icon("alert", 18)}</span><div><small>COMPROMIS MOYENS</small><b>${sim.mean.toFixed(1)}</b></div></div>
        <div class="cs" onclick="location.hash='cascade'"><span class="ic g">${icon("shield", 18)}</span><div><small>BUDGET D'AUDIT</small><b>${budget}</b></div></div>
      </div>
      <div class="ph sub"><h3>Propagation moyenne</h3><small>paquets compromis par vague · patient zéro : ${patient}</small></div>
      ${lineChart([{ values: sim.curve, color: "#a78bfa", area: true }], { xlabels: sim.curve.map((_, i) => "v" + i), max: NODES.length })}
    </section>

    <section class="panel v">
      <div class="ph"><div><h3>Statut de sécurité</h3><small>Détection des menaces de la chaîne logistique</small></div></div>
      ${gauge(prot, "#9b5cff", `<div class="shield">${icon("shield", 84)}</div>`)}
      <div class="lvl"><small>NIVEAU DE MENACE</small><b style="color:#a78bfa">${high >= 5 ? "ÉLEVÉ" : "MODÉRÉ"}</b><small>${audited.size} paquets audités en priorité</small></div>
      <div class="ph sub"><h3>Détection des menaces</h3><a class="link" href="#toprisk">VOIR TOUT</a></div>
      ${threats.map((n) => `<div class="threat">
          <span class="ic r">${icon("alert", 16)}</span>
          <div><b>${n.id}</b><small>${nDependents(n.id)} dépendants · risque ${pct(n.risk)}%</small></div>
          <span><em style="color:${riskColor(n.risk)}">${isCritical(n.risk) ? "Critique" : riskLabel(n.risk)}</em></span></div>`).join("")}
    </section>
  </div>`;

  animateGauges(root);
  const nodes = NODES.map((n) => ({
    id: n.id, risk: n.risk, size: 6 + nDependents(n.id) * 2.5,
    color: audited.has(n.id) ? "#3b82f6" : riskColor(n.risk),
  }));
  const s = mountGraph(root.querySelector("#g"), { nodes, edges: EDGES });
  root.querySelector("#zi").onclick = s.zoomIn;
  root.querySelector("#zo").onclick = s.zoomOut;
  root.querySelector("#zr").onclick = s.reset;
  return () => s.kill();
}
