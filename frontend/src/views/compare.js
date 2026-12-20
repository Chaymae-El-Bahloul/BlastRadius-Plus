import { NODES, monteCarlo, STRATEGIES } from "../data.js";

export async function render(root) {
  root.innerHTML = `
  <section class="panel">
    <div class="controls">
      <label>Patient zéro<select id="p">${NODES.map((n) => `<option ${n.id === "ms" ? "selected" : ""}>${n.id}</option>`).join("")}</select></label>
      <label>Budget égal pour toutes<input id="b" type="number" min="1" max="10" value="3" style="width:90px"/></label>
      <button id="run">⚔ Comparer</button>
    </div>
    <div class="insight" id="insight"></div>
    <div class="rankgrid" id="rank"></div>
    <div class="chart-box" id="bars"></div>
  </section>`;
  const $ = (s) => root.querySelector(s);
  function run() {
    const patient = $("#p").value, budget = +$("#b").value || 1;
    const res = Object.entries(STRATEGIES).map(([k, name]) => ({ k, name, ...monteCarlo({ patient, strategy: k, budget, runs: 600 }) }))
      .sort((a, b) => a.mean - b.mean);
    const worst = res[res.length - 1].mean;
    $("#insight").innerHTML = `Meilleure stratégie : <b>${res[0].name}</b> — ${res[0].mean.toFixed(2)} paquets compromis en moyenne, contre ${worst.toFixed(2)} pour « ${res[res.length - 1].name} ».`;
    $("#rank").innerHTML = res.map((r, i) => `<div class="rank ${i === 0 ? "win" : ""}">
      <em>#${i + 1} ${i === 0 ? "🏆" : ""}</em><strong>${r.name}</strong>
      <span>${r.mean.toFixed(2)} compromis</span><small>Protection ${Math.round(r.protection)}%</small></div>`).join("");
    $("#bars").innerHTML = `<h3 style="margin-top:0">Paquets compromis en moyenne</h3>` + res.map((r, i) => `<div class="srow"><span>${r.name}</span>
      <div class="track"><div style="width:${(r.mean / worst) * 100}%;background:${i === 0 ? "#f59e0b" : "#8b5cf6"}"></div></div><b>${r.mean.toFixed(2)}</b></div>`).join("");
  }
  $("#run").onclick = run; $("#p").onchange = run; run();
}
