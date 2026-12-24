import '../dashboard.css';
import { api, DEMO, getReference } from '../api.js';
import { heroMarkup, mountHero } from '../hero.js';
import { referencePanel } from '../reference.js';
import { mount, icon, riskColor, riskLabel, HIGH, MID } from '../graphview.js';
import { buildGraph } from '../graphutil.js';
import { areaChart } from '../charts.js';
import { mountGlobe } from '../globe.js';

const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const fmt = n => (n == null ? '-' : n.toLocaleString('fr-FR'));
const share = (n, total) => (total ? `${((100 * n) / total).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} %` : '-');

export async function render(root) {
  const wait = root.firstElementChild;
  // Le Hero s'affiche sans attendre les calculs
  const reference = await getReference();
  if (wait && !wait.isConnected) return; // l'utilisateur a changé de page
  root.innerHTML = `${heroMarkup(reference)}<div id="below"><p class="muted">Chargement des données…</p></div>`;
  const stopHero = mountHero(root.querySelector('.hero'));
  const below = root.querySelector('#below');

  let ov;
  try {
    ov = await api.overview();
  } catch (err) {
    stopHero();
    throw err;
  }
  if (!below.isConnected) { stopHero(); return; }

  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const stats = ov.stats;
  const levels = stats
    ? [['Top 0,1 %', stats.levels.critical, '#ec4899'], ['0,1 à 1 %', stats.levels.high, '#8b5cf6'],
       ['1 à 10 %', stats.levels.medium, '#3b82f6'], ['90 % restants', stats.levels.low, '#22d3ee']]
    : [['Forte', ov.packages.filter(p => p.risk >= HIGH).length, '#ef4444'],
       ['Moyenne', ov.packages.filter(p => p.risk >= MID && p.risk < HIGH).length, '#8b5cf6'],
       ['Faible', ov.packages.filter(p => p.risk != null && p.risk < MID).length, '#38bdf8']];
  const total = levels.reduce((s, l) => s + l[1], 0);
  let from = 0;
  const donut = levels.map(([, n, c]) => {
    const to = from + (total ? (100 * n) / total : 0);
    const part = `${c} ${from}% ${to}%`;
    from = to;
    return part;
  }).join(',');

  // Indicateurs : données chargées (démo) ou résultats de référence (réel)
  const demo = ov.mode === 'demo';
  const runs = demo ? ov.compare?.runs : reference?.runs;
  const kpi = (go, ic, color, label, value, note) => `
    <button class="kpi tilt" data-go="${go}" style="--k:${color}">
      <span class="kpi-ic">${icon(ic, 30)}</span>
      <span><small>${label}</small><b>${value}</b><em>${note}</em></span></button>`;
  const none = text => `<p class="muted">${text}</p>`;
  const patch = ov.patch?.raw;

  below.innerHTML = `
  <div class="d3">
    <section class="globe-band" aria-labelledby="globe-title">
      <div class="globe-text"><h3 id="globe-title">Le globe des dépendances</h3>
        <p class="muted">Les nœuds les plus centraux ${demo ? 'du jeu de démonstration (fictif)' : 'de l\'échantillon'} et quelques-uns de leurs dépendants.</p>
        <p class="muted" id="hover">Glisser pour tourner · ${ov.packages.length} nœuds affichés</p></div>
      <div class="globe"><canvas id="globe" aria-label="Globe 3D des nœuds les plus centraux"></canvas></div>
    </section>

    <h3 class="section">Control Center${demo ? ' · données fictives' : ''}</h3>
    <div class="kpis">
      ${kpi('search', 'layers', '#22d3ee', 'Nœuds du graphe', demo ? fmt(ov.packages.length) : fmt(stats?.nodes ?? reference?.nodes), demo ? 'jeu de démonstration' : 'échantillon npm')}
      ${kpi('search', 'nodes', '#3b82f6', 'Relations de dépendance', demo ? fmt(ov.links.length) : fmt(reference?.edges), demo ? 'jeu de démonstration' : 'liens directs')}
      ${kpi('compare', 'shield', '#8b5cf6', 'Stratégies comparées', ov.compare?.curves.length ?? reference?.strategies ?? '-', 'à budget égal')}
      ${kpi('compare', 'refresh', '#ec4899', 'Répétitions', runs ?? '-', demo ? 'exemple de démonstration' : `résultats de référence · graine ${reference?.seed}`)}
    </div>

    ${demo ? '' : referencePanel(reference)}

    <div class="duo">
      <section class="panel">
        <div class="ph"><h3>Graphe des dépendances</h3><a class="link" href="#search">VOIR TOUT</a></div>
        <div class="graph" id="g"></div>
      </section>
      <section class="panel">
        <div class="ph"><h3>Diffusion du correctif</h3><a class="link" href="#patch">DÉTAIL</a></div>
        ${patch ? `<p class="muted">${esc(patch.package)} · ${fmt(patch.n_adopters)} dépendants · q = ${patch.q}</p>${areaChart(ov.patch.curve, 520, 230)}
          <div class="tags"><em>50 % : ${patch.median_delay ?? '-'} pas</em><em>90 % : ${patch.p90_delay ?? '-'} pas</em></div>`
          : none('Indisponible dans ce mode.')}
      </section>
    </div>

    <div class="row3">
      <section class="panel">
        <div class="ph"><h3>Répartition de la centralité</h3><small>${stats ? 'tous les nœuds' : 'graphe affiché'}</small></div>
        <div class="dist">
          <div class="donut" style="background:conic-gradient(${donut})"><span><b>${fmt(total)}</b><small>nœuds</small></span></div>
          <ul>${levels.map(([name, n, c]) => `<li><i class="dot" style="background:${c}"></i>${name}<b>${share(n, total)}</b></li>`).join('')}</ul>
        </div>
      </section>
      <section class="panel">
        <div class="ph"><h3>Nœuds les plus centraux</h3><a class="link" href="#toprisk">VOIR TOUT</a></div>
        ${ov.top.length ? ov.top.map((p, i) => `
          <div class="rk"><span>${i + 1}</span><b title="${esc(p.name)}">${esc(p.name)}</b>
            <em style="color:${riskColor(p.risk_score)}">${riskLabel(p.risk_score)}</em>
            <div class="track"><div style="width:${(p.risk_score ?? 0) * 100}%;background:${riskColor(p.risk_score)}"></div></div>
            <span>${p.risk_score == null ? '-' : Math.round(p.risk_score * 100)}</span></div>`).join('') : none('Indisponible sans les fichiers Parquet.')}
      </section>
      <section class="panel">
        <div class="ph"><h3>Avis de sécurité</h3><small>les plus sévères</small></div>
        ${ov.vulns.map(v => `
          <div class="threat"><span class="ic r">${icon('shield', 16)}</span>
            <div><b>${esc(v.pkg)}</b><small>${esc(v.cve)}</small></div>
            <span><em>${esc(v.severity)}</em></span></div>`).join('') || none('Aucun avis disponible.')}
      </section>
    </div>
  </div>`;

  below.querySelectorAll('[data-go]').forEach(el => { el.onclick = () => { location.hash = el.dataset.go; }; });

  // Inclinaison 3D au survol des indicateurs
  if (!calm) below.querySelectorAll('.tilt').forEach(el => {
    el.onpointermove = e => {
      const r = el.getBoundingClientRect();
      el.style.setProperty('--ry', `${((e.clientX - r.left) / r.width - 0.5) * 8}deg`);
      el.style.setProperty('--rx', `${(0.5 - (e.clientY - r.top) / r.height) * 8}deg`);
    };
    el.onpointerleave = () => { el.style.removeProperty('--rx'); el.style.removeProperty('--ry'); };
  });

  const sigma = mount(below.querySelector('#g'), buildGraph(ov));
  const stopGlobe = mountGlobe(below.querySelector('#globe'), ov, below.querySelector('#hover'), calm);
  return () => { stopHero(); sigma.kill(); stopGlobe(); };
}
