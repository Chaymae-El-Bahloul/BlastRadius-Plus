import { NODES, nDependents, byId } from "../data.js";
import { lineChart, legend } from "../ui.js";

const SPEEDS = [["Rapide", 5, "#34d399"], ["Normal", 15, "#38bdf8"], ["Lent", 40, "#f87171"]];
const adoption = (t, tau) => 100 * (1 - Math.exp(-t / tau));

export async function render(root) {
  root.innerHTML = `
  <section class="panel">
    <div class="controls">
      <label>Paquet corrigé<select id="p">${[...NODES].sort((a, b) => nDependents(b.id) - nDependents(a.id)).map((n) => `<option>${n.id}</option>`).join("")}</select></label>
      <label>Jour : <b id="dv">15</b><input id="d" type="range" min="0" max="60" value="15"/></label>
    </div>
    <div class="cards" id="cards"></div>
    <div class="chart-box"><h3 style="margin-top:0">Adoption du correctif (%)</h3><div id="chart"></div>
    ${legend(SPEEDS.map(([n, , c]) => [c, n]))}</div>
  </section>`;
  const $ = (s) => root.querySelector(s);
  const days = Array.from({ length: 61 }, (_, i) => i);
  $("#chart").innerHTML = lineChart(SPEEDS.map(([, tau, color]) => ({ values: days.map((d) => adoption(d, tau)), color })),
    { xlabels: days.map((d) => (d % 10 === 0 ? "J" + d : "")), max: 100, unit: "%" });
  function draw() {
    const id = $("#p").value, t = +$("#d").value, n = nDependents(id);
    $("#dv").textContent = t;
    $("#cards").innerHTML = SPEEDS.map(([name, tau, c]) => {
      const a = adoption(t, tau);
      return `<div class="card"><span>${name} · J${t}</span><b style="color:${c}">${Math.round(a)}%</b>
        <span>${Math.round((n * a) / 100)}/${n} dépendants corrigés · 90 % en ${Math.round(tau * Math.LN10)} j</span></div>`;
    }).join("");
  }
  $("#p").onchange = draw; $("#d").oninput = draw; draw();
}
