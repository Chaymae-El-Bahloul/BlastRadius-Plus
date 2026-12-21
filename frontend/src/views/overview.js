import '../dashboard.css';
import { api, DEMO, highCount } from '../api.js';
import { mount, icon, riskColor, riskLabel, HIGH, MID } from '../graphview.js';
import { buildGraph } from '../graphutil.js';
import { areaChart } from '../charts.js';
import { mountGlobe } from '../globe.js';

const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const fmt = n => n.toLocaleString('fr-FR');
const share = (n, total) => (total ? `${+((100 * n) / total).toFixed(1)} %` : '-');

// Totaux de tout l'écosystème (results/metrics.parquet) ; null si l'API ne les a pas
async function fetchStats() {
  if (DEMO) return null;
  try {
    const r = await fetch(`${import.meta.env.VITE_API_URL ?? ''}/api/stats`);
    return r.ok ? await r.json() : null;
  } catch { return null; }
}

export async function render(root) {
  const wait = root.firstElementChild;
  const [ov, stats] = await Promise.all([api.overview(), fetchStats()]);
  if (wait && !wait.isConnected) return; // l'utilisateur a changé de page

  const shown = ov.packages.length;
  const levels = stats
    ? [['Critique', stats.levels.critical, '#ef4444'], ['Élevé', stats.levels.high, '#f59e0b'],
       ['Moyen', stats.levels.medium, '#38bdf8'], ['Faible', stats.levels.low, '#34d399']]
    : [['Élevé', highCount(ov), '#ef4444'],
       ['Moyen', ov.packages.filter(p => p.risk >= MID && p.risk < HIGH).length, '#8b5cf6'],
       ['Faible', ov.packages.filter(p => p.risk != null && p.risk < MID).length, '#38bdf8']];
  const total = levels.reduce((s, l) => s + l[1], 0);
  let from = 0;
  const donut = levels.map(([, n, c]) => {
    const to = from + (total ? (100 * n) / total : 0);
    const part = `${c} ${from}% ${to}%`;
    from = to;
    return part;
  }).join(',');
  const budget = Math.max(...ov.compare.curves.flatMap(c => c.points.map(p => p.budget)));

  const kpi = (go, ic, color, label, value, note) => `
    <button class="kpi tilt" data-go="${go}" style="--k:${color}">
      <span class="kpi-ic">${icon(ic, 30)}</span>
      <span><small>${label}</small><b>${value}</b><em>${note}</em></span></button>`;

  root.innerHTML = `
  <div class="d3">
    <div class="kpis">
      ${kpi('search', 'layers', '#38bdf8', 'Paquets', fmt(stats?.packages ?? shown), stats ? 'dans les données' : 'affichés')}
      ${kpi('toprisk', 'alert', '#ef4444', stats ? 'Risques critiques' : 'Risques élevés',
        fmt(stats ? stats.levels.critical : highCount(ov)), stats ? 'classement PageRank' : 'sur le graphe affiché')}
      ${kpi('search', 'nodes', '#8b5cf6', 'Dépendances', fmt(stats?.edges ?? ov.links.length), stats ? 'liens directs' : 'affichées')}
      ${kpi('compare', 'shield', '#10b981', 'Protection', `${ov.protection}%`, `${esc(ov.strategy)}, budget ${+(budget * 100).toFixed(1)} %`)}
    </div>

    <div class="stage">
      <section class="panel tilt side left">
        <div class="ph"><h3>Graphe des dépendances</h3><a class="link" href="#search">VOIR TOUT</a></div>
        <div class="graph" id="g"></div>
      </section>
      <div class="globe">
        <canvas id="globe" aria-label="Globe 3D des paquets les plus influents"></canvas>
        <p class="muted" id="hover">Glisser pour tourner · ${shown} paquets</p>
      </div>
      <section class="panel tilt side right">
        <div class="ph"><h3>Diffusion du correctif</h3><a class="link" href="#patch">DÉTAIL</a></div>
        ${areaChart(ov.patch.curve, 360, 190)}
        <div class="tags"><em>50 % : ${ov.patch.steps_50 ?? '-'} pas</em><em>90 % : ${ov.patch.steps_90 ?? '-'} pas</em></div>
      </section>
    </div>

    <div class="row3">
      <section class="panel tilt">
        <div class="ph"><h3>Répartition du risque</h3><small>${stats ? 'tous les identifiants' : 'graphe affiché'}</small></div>
        <div class="dist">
          <div class="donut" style="background:conic-gradient(${donut})"><span><b>${fmt(total)}</b><small>paquets</small></span></div>
          <ul>${levels.map(([name, n, c]) => `<li><i class="dot" style="background:${c}"></i>${name}<b>${share(n, total)}</b></li>`).join('')}</ul>
        </div>
      </section>
      <section class="panel tilt">
        <div class="ph"><h3>Paquets les plus à risque</h3><a class="link" href="#toprisk">VOIR TOUT</a></div>
        ${ov.top.map((p, i) => `
          <div class="rk"><span>${i + 1}</span><b title="${esc(p.name)}">${esc(p.name)}</b>
            <em style="color:${riskColor(p.risk_score)}">${riskLabel(p.risk_score)}</em>
            <div class="track"><div style="width:${(p.risk_score ?? 0) * 100}%;background:${riskColor(p.risk_score)}"></div></div>
            <span>${p.risk_score == null ? '-' : Math.round(p.risk_score * 100)}</span></div>`).join('')}
      </section>
      <section class="panel tilt">
        <div class="ph"><h3>Vulnérabilités</h3><small>les plus sévères</small></div>
        ${ov.vulns.map(v => `
          <div class="threat"><span class="ic r">${icon('shield', 16)}</span>
            <div><b>${esc(v.pkg)}</b><small>${esc(v.cve)}</small></div>
            <span><em>${esc(v.severity)}</em></span></div>`).join('') || '<p class="muted">Aucune.</p>'}
      </section>
    </div>
  </div>`;

  root.querySelectorAll('[data-go]').forEach(el => { el.onclick = () => { location.hash = el.dataset.go; }; });

  // Inclinaison 3D au survol
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!calm) root.querySelectorAll('.tilt').forEach(el => {
    el.onpointermove = e => {
      const r = el.getBoundingClientRect();
      el.style.setProperty('--ry', `${((e.clientX - r.left) / r.width - 0.5) * 8}deg`);
      el.style.setProperty('--rx', `${(0.5 - (e.clientY - r.top) / r.height) * 8}deg`);
    };
    el.onpointerleave = () => { el.style.removeProperty('--rx'); el.style.removeProperty('--ry'); };
  });

  const sigma = mount(root.querySelector('#g'), buildGraph(ov));
  const stopGlobe = mountGlobe(root.querySelector('#globe'), ov, root.querySelector('#hover'), calm);
  return () => { sigma.kill(); stopGlobe(); };
}
