import { api, esc, getPackage, getDependents, getDependencies } from '../api.js';
import { mount, riskColor, riskLabel, COLORS } from '../graphview.js';
import { buildGraph } from '../graphutil.js';

const pct = v => (v == null ? '-' : `${Math.round(v * 100)}%`);

export async function render(root) {
  const ov = await api.overview();
  root.innerHTML = `
  <div class="controls">
    <label>Recherche<input id="q" placeholder="nom dans le sous-graphe affiché"></label>
    <label>Centralité (PageRank)<select id="lvl">
      <option value="all">Tous</option><option value="high">Forte</option>
      <option value="mid">Moyenne</option><option value="low">Faible</option></select></label>
  </div>
  <div class="explorer">
    <div class="panel"><div class="graph" id="g"></div>
      <div class="legend"><span><i class="dot" style="background:#ef4444"></i>Centralité forte</span>
        <span><i class="dot" style="background:#8b5cf6"></i>Moyenne</span>
        <span><i class="dot" style="background:#38bdf8"></i>Faible</span>
        <span><i class="dot" style="background:${COLORS.center}"></i>Sélectionné</span></div></div>
    <div class="panel fiche" id="fiche"><h3>Fiche du nœud</h3><p class="muted">Clique sur un nœud du graphe.</p></div>
  </div>`;

  const graph = buildGraph(ov);
  const sigma = mount(root.querySelector('#g'), graph);
  const state = { q: '', lvl: 'all', sel: null };
  const byId = Object.fromEntries(ov.packages.map(p => [p.id, p]));
  const lvlOf = r => riskLabel(r) === 'Forte' ? 'high' : riskLabel(r) === 'Moyenne' ? 'mid' : 'low';
  const visible = id => {
    const p = byId[id];
    return (!state.q || p.name.toLowerCase().includes(state.q)) && (state.lvl === 'all' || lvlOf(p.risk) === state.lvl);
  };

  sigma.setSetting('nodeReducer', (id, a) => {
    if (!visible(id)) return { ...a, hidden: true };
    return id === state.sel ? { ...a, color: COLORS.center, size: a.size + 4, zIndex: 2 } : a;
  });
  sigma.setSetting('edgeReducer', (e, a) =>
    visible(graph.source(e)) && visible(graph.target(e)) ? a : { ...a, hidden: true });

  async function select(id) {
    state.sel = id;
    sigma.refresh();
    let p, deps, dependsOn;
    try {
      [p, deps, dependsOn] = await Promise.all([getPackage(id), getDependents(id), getDependencies(id)]);
    } catch (err) {
      root.querySelector('#fiche').textContent = `Fiche indisponible pour ${id} (erreur ${err.message})`;
      return;
    }
    const list = arr => arr.length ? arr.map(x => `<li>${esc(x.name)}</li>`).join('') : '<li class="muted">Aucun</li>';
    root.querySelector('#fiche').innerHTML = `
      <h3>${esc(p.name)}</h3>
      <span class="badge" style="--c:${riskColor(p.risk_score)}">${riskLabel(p.risk_score)} · ${pct(p.risk_score)}</span>
      <p class="muted">Dépendants : ${p.dependents_direct ?? '-'} directs, ${p.dependents_transitive ?? '-'} transitifs<br>
        Avis de sécurité connu : ${p.vulnerability == null ? '-' : ov.mode === 'demo' ? pct(p.vulnerability) : p.vulnerability ? 'oui' : 'non'}</p>
      <h4>Dépendants directs (sous-graphe affiché)</h4><ul>${list(deps)}</ul>
      <h4>Dépend de (sous-graphe affiché)</h4><ul>${list(dependsOn)}</ul>
      <h4>Vulnérabilités</h4>
      ${p.vulnerabilities?.length ? p.vulnerabilities.map(v =>
        `<div class="alert"><b>${esc(v.vuln_id)}</b><span>CVSS ${esc(v.severity ?? 'inconnu')}</span><em>version corrigée : ${esc(v.fixed_version ?? 'non renseignée')}</em></div>`).join('')
        : p.vulnerabilities ? '<p class="muted">Aucun avis GHSA dans les données.</p>' : '<p class="muted">Information non disponible.</p>'}`;
  }

  sigma.on('clickNode', ({ node }) => select(node));
  root.querySelector('#q').oninput = e => { state.q = e.target.value.trim().toLowerCase(); sigma.refresh(); };
  root.querySelector('#lvl').onchange = e => { state.lvl = e.target.value; sigma.refresh(); };
  return () => sigma.kill();
}
