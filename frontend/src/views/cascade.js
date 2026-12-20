import { NODES, EDGES, byId, nDependents, pct, monteCarlo, STRATEGIES } from "../data.js";
import { mountGraph, icon, COLORS } from "../graphview.js";
import { lineChart, legend } from "../ui.js";

export async function render(root) {
  const opts = (o, sel) => o.map(([v, t]) => `<option value="${v}" ${v === sel ? "selected" : ""}>${t}</option>`).join("");
  root.innerHTML = `
  <section class="panel">
    <div class="controls">
      <label>Patient zéro<select id="p">${opts(NODES.map((n) => [n.id, n.id]), "ms")}</select></label>
      <label>Stratégie d'audit<select id="s">${opts(Object.entries(STRATEGIES), "weighted")}</select></label>
      <label>Budget (paquets audités)<input id="b" type="number" min="0" max="10" value="3" style="width:90px"/></label>
      <label>Simulations<select id="r">${opts([[200, "200"], [500, "500"], [2000, "2000"]], "500")}</select></label>
      <button id="run">▶ Lancer la simulation</button>
    </div>
    <div class="cards" id="cards"></div>
    <div class="ph"><div><h3>Cascade de compromission</h3><small>Rouge = compromis (probabilité > 50 %) · Violet = exposé · Bleu = audité</small></div></div>
    <div class="graph" id="g"></div>
    ${legend([[COLORS.center, "Patient zéro"], [COLORS.compromised, "Compromis"], ["#8b5cf6", "Exposé"], [COLORS.audited, "Audité"], [COLORS.healthy, "Sain"]])}
    <div class="ph sub"><h3>Propagation par vague</h3><small>nombre moyen de paquets compromis</small></div>
    <div id="chart"></div>
  </section>`;
  const $ = (s) => root.querySelector(s);
  let s = null;

  function run() {
    const patient = $("#p").value, strategy = $("#s").value, budget = +$("#b").value || 0, runs = +$("#r").value;
    const sim = monteCarlo({ patient, strategy, budget, runs });
    const aud = new Set(sim.audited);
    $("#cards").innerHTML = `
      <div class="card"><span>Compromis (moyenne)</span><b style="color:#f87171">${sim.mean.toFixed(2)}</b></div>
      <div class="card"><span>Protection</span><b style="color:#34d399">${Math.round(sim.protection)}%</b></div>
      <div class="card"><span>Paquets audités</span><b>${strategy === "random" ? "aléatoires" : sim.audited.join(", ") || "aucun"}</b></div>
      <div class="card"><span>Simulations Monte Carlo</span><b>${runs}</b></div>`;
    const nodes = NODES.map((n) => {
      const pr = sim.prob[n.id];
      const color = n.id === patient ? COLORS.center : aud.has(n.id) ? COLORS.audited : pr > 0.5 ? COLORS.compromised : pr > 0.05 ? "#8b5cf6" : COLORS.healthy;
      return { id: n.id, color, size: 6 + nDependents(n.id) * 2.5 };
    });
    if (s) s.kill();
    s = mountGraph($("#g"), { nodes, edges: EDGES });
    $("#chart").innerHTML = lineChart([{ values: sim.curve, color: "#f87171", area: true }], { xlabels: sim.curve.map((_, i) => "v" + i), max: NODES.length });
  }
  $("#run").onclick = run;
  run();
  return () => s && s.kill();
}
