import { NODES, EDGES, byId, dependentsOf, dependenciesOf, nDependents, pct } from "../data.js";
import { mountGraph, riskColor, riskLabel, COLORS } from "../graphview.js";
import { legend } from "../ui.js";

export async function render(root) {
  root.innerHTML = `
  <div class="explorer">
    <section class="panel">
      <div class="controls">
        <label>Recherche<input id="q" placeholder="ex : lodash" /></label>
        <label>Niveau<select id="lvl"><option value="">Tous</option><option value="h">Élevé</option><option value="m">Moyen</option><option value="l">Faible</option></select></label>
        <span class="muted" id="count"></span>
        <span class="zoom" style="margin-left:auto"><button id="zi">+</button><button id="zo">−</button><button id="zr">⟲</button></span>
      </div>
      <div class="graph" id="g"></div>
      ${legend([[COLORS.center, "Paquet sélectionné"], [COLORS.dependent, "Dépendants"], [COLORS.dependency, "Dépendances"]])}
      <table style="margin-top:12px"><thead><tr><th>Paquet</th><th>Risque</th><th>Dépendants</th></tr></thead><tbody id="rows"></tbody></table>
    </section>
    <section class="panel v fiche" id="fiche"><h3>Fiche détaillée</h3><p class="muted">Clique sur un paquet dans la liste ou dans le graphe.</p></section>
  </div>`;
  const $ = (s) => root.querySelector(s);
  const level = (r) => (r >= 0.45 ? "h" : r >= 0.3 ? "m" : "l");
  const nodes = NODES.map((n) => ({ id: n.id, risk: n.risk, size: 6 + nDependents(n.id) * 2.5 }));
  const s = mountGraph($("#g"), { nodes, edges: EDGES });
  $("#zi").onclick = s.zoomIn; $("#zo").onclick = s.zoomOut; $("#zr").onclick = s.reset;

  function select(id) {
    const dependents = new Set(dependentsOf[id]), deps = new Set(dependenciesOf[id]);
    s.graph.forEachNode((n) => s.graph.setNodeAttribute(n, "color",
      n === id ? COLORS.center : dependents.has(n) ? COLORS.dependent : deps.has(n) ? COLORS.dependency : "#334155"));
    s.refresh();
    const p = byId[id];
    const chips = (a) => a.length ? a.map((x) => `<span class="badge" style="--c:${riskColor(byId[x].risk)};cursor:pointer" data-go="${x}">${x}</span>`).join(" ") : '<span class="muted">aucun</span>';
    $("#fiche").innerHTML = `<h3>${id}</h3>
      <span class="badge" style="--c:${riskColor(p.risk)}">${riskLabel(p.risk)} · ${pct(p.risk)}%</span>
      <h4>Dépendants (${dependents.size})</h4><div class="tags" style="flex-wrap:wrap">${chips([...dependents])}</div>
      <h4>Dépendances (${deps.size})</h4><div class="tags" style="flex-wrap:wrap">${chips([...deps])}</div>
      <p class="muted" style="margin-top:14px">Si ce paquet est compromis, ses ${dependents.size} dépendants directs sont exposés.</p>`;
    $("#fiche").querySelectorAll("[data-go]").forEach((b) => (b.onclick = () => select(b.dataset.go)));
  }
  s.on("clickNode", ({ node }) => select(node));

  function draw() {
    const q = $("#q").value.trim().toLowerCase(), l = $("#lvl").value;
    const list = [...NODES].sort((a, b) => b.risk - a.risk).filter((n) => n.id.includes(q) && (!l || level(n.risk) === l));
    $("#count").textContent = `${list.length} résultat(s)`;
    $("#rows").innerHTML = list.map((n) => `<tr class="clickable" data-id="${n.id}"><td><b>${n.id}</b></td>
      <td><span class="badge" style="--c:${riskColor(n.risk)}">${riskLabel(n.risk)} · ${pct(n.risk)}%</span></td><td>${nDependents(n.id)}</td></tr>`).join("");
  }
  $("#q").oninput = draw; $("#lvl").onchange = draw;
  $("#rows").onclick = (e) => { const tr = e.target.closest("tr"); if (tr) select(tr.dataset.id); };
  draw();
  return () => s.kill();
}
