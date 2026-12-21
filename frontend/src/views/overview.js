import { api, riskLevel, highCount } from '../api.js';
import { mount, icon, HIGH } from '../graphview.js';
import { buildGraph } from '../graphutil.js';
import { gauge, animateGauges, areaChart } from '../charts.js';

const SEV = { Critique: 'var(--red)', 'Élevée': '#f59e0b' };
const LEVEL_COLOR = { FAIBLE: '#34d399', 'MODÉRÉ': '#f59e0b', 'ÉLEVÉ': '#ef4444' };

export async function render(root) {
  const ov = await api.overview();
  const N = ov.packages.length;
  const high = highCount(ov);
  const level = riskLevel(high / N);
  const top = [...ov.packages].sort((a, b) => b.risk - a.risk).slice(0, 5);
  const protLabel = ov.protection >= 60 ? 'OPTIMALE' : ov.protection >= 30 ? 'CORRECTE' : 'FAIBLE';

  root.innerHTML = `
  <div class="tri">
    <section class="panel">
      <div class="ph"><div><h3>Vue d'ensemble</h3><small>Protection et paquets à auditer</small></div></div>
      ${gauge(ov.protection, `<div><small>PROTECTION</small><b>${ov.protection}%</b><em class="ok">${protLabel}</em></div>`)}
      <div class="chips4">
        <div class="cs" data-go="search"><span class="ic">${icon('layers')}</span><div><small>PAQUETS</small><b>${N}</b></div></div>
        <div class="cs" data-go="search"><span class="ic v">${icon('nodes')}</span><div><small>LIENS</small><b>${ov.links.length}</b></div></div>
        <div class="cs" data-go="toprisk"><span class="ic r">${icon('alert')}</span><div><small>RISQUE ÉLEVÉ</small><b>${high}</b></div></div>
        <div class="cs" data-go="compare"><span class="ic g">${icon('shield')}</span><div><small>STRATÉGIE</small><b class="sm">${ov.strategy}</b></div></div>
      </div>
      <div class="ph sub"><h3>Paquets à auditer</h3><a class="link" href="#toprisk">VOIR TOUT</a></div>
      ${top.map(p => `
        <div class="proc"><span class="ic">${icon('layers', 16)}</span>
          <div><b>${p.name}</b><small>${p.dependents} dépendants</small></div>
          <div class="track"><div style="width:${p.risk * 100}%;background:#ef4444"></div></div>
          <span>${Math.round(p.risk * 100)}%</span></div>`).join('')}
    </section>

    <section class="panel">
      <div class="ph"><div><h3>Graphe des dépendances</h3><small>Paquets = nœuds, dépendances = relations</small></div>
        <div class="zoom"><button id="zin">+</button><button id="zout">&minus;</button></div></div>
      <div class="graph" id="g"></div>
      <div class="statrow">
        <div class="cs" data-go="search"><span class="ic">${icon('layers')}</span><div><small>NŒUDS</small><b>${N}</b></div></div>
        <div class="cs" data-go="search"><span class="ic v">${icon('nodes')}</span><div><small>RELATIONS</small><b>${ov.links.length}</b></div></div>
        <div class="cs" data-go="toprisk"><span class="ic r">${icon('alert')}</span><div><small>RISQUE ÉLEVÉ</small><b>${high}</b></div></div>
        <div class="cs" data-go="patch"><span class="ic g">${icon('refresh')}</span><div><small>CORRECTIF 90 %</small><b>${ov.patch.steps_90} pas</b></div></div>
      </div>
      <div class="ph sub"><h3>Diffusion du correctif</h3>
        <div class="tags"><em>50 % : ${ov.patch.steps_50} pas</em><em>90 % : ${ov.patch.steps_90} pas</em></div></div>
      ${areaChart(ov.patch.curve)}
    </section>

    <section class="panel v">
      <div class="ph"><div><h3>Statut de sécurité</h3><small>Niveau de risque de l'écosystème</small></div></div>
      ${gauge(Math.round((high / N) * 100), `<span class="shield">${icon('shield', 64)}</span>`)}
      <div class="lvl"><small>NIVEAU DE RISQUE</small><b style="color:${LEVEL_COLOR[level]}">${level}</b>
        <small>${high} paquets à risque élevé sur ${N}</small></div>
      <div class="ph sub"><h3>Alertes vulnérabilités</h3><small>${ov.vulns.length} récentes</small></div>
      ${ov.vulns.map(a => `
        <div class="threat"><span class="ic r">${icon('shield', 16)}</span>
          <div><b>${a.pkg}</b><small>${a.cve}</small></div>
          <span><em style="color:${SEV[a.severity] ?? 'var(--accent)'}">${a.severity}</em><small>correctif ${a.fix}</small></span></div>`).join('')}
    </section>
  </div>`;

  animateGauges(root);
  root.querySelectorAll('[data-go]').forEach(el => { el.onclick = () => { location.hash = el.dataset.go; }; });
  const sigma = mount(root.querySelector('#g'), buildGraph(ov));
  const cam = sigma.getCamera();
  root.querySelector('#zin').onclick = () => cam.animatedZoom({ duration: 200 });
  root.querySelector('#zout').onclick = () => cam.animatedUnzoom({ duration: 200 });
  return () => sigma.kill();
}
