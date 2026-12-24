import { api, esc, getPatch, patchCurve, DEMO } from '../api.js';
import { areaChart } from '../charts.js';

export async function render(root) {
  const ov = await api.overview();
  let alive = true, request = 0;
  root.innerHTML = `
  <form class="controls" id="f">
    <label>Nœud corrigé<input id="pkg" list="names" value="${esc(ov.patch?.raw.package ?? '@types/node')}" ${DEMO ? 'disabled' : ''}>
      <datalist id="names">${ov.packages.map(p => `<option value="${esc(p.name)}">`).join('')}</datalist></label>
    <label>Probabilité d'adoption q<select id="q" ${DEMO ? 'disabled' : ''}><option>0.1</option><option selected>0.3</option><option>0.5</option></select></label>
    <button ${DEMO ? 'disabled' : ''}>Calculer</button>
    ${DEMO ? '<span class="muted">Démonstration : un seul exemple enregistré.</span>' : ''}
  </form>
  <div id="out"></div>`;
  const out = root.querySelector('#out');

  function show(r) {
    if (!r.n_adopters) {
      out.innerHTML = `<div class="insight"><b>${esc(r.package)}</b> n'a aucun dépendant dans l'échantillon : il n'y a rien à diffuser. Choisissez un autre nœud.</div>`;
      return;
    }
    const card = (label, value) => `<div class="card"><span>${label}</span><b>${value}</b></div>`;
    out.innerHTML = `
    <div class="cards">${card('Nœud corrigé', esc(r.package))}${card('Dépendants atteints', r.n_adopters.toLocaleString('fr-FR'))}
      ${card('Délai médian (50 %)', `${r.median_delay ?? '-'} pas`)}${card('Délai P90 (90 %)', `${r.p90_delay ?? '-'} pas`)}
      ${card('Délai maximal', `${r.delays.reduce((m, d) => Math.max(m, d), 0)} pas`)}</div>
    <div class="chart-box"><div class="ph"><h3>Part des dépendants ayant adopté le correctif</h3>
      <div class="tags"><em>q = ${r.q}</em><em>graine ${r.seed}</em></div></div>${areaChart(patchCurve(r), 900, 280)}</div>
    <p class="muted">Les pas sont des pas de simulation, pas des jours.</p>`;
  }

  if (ov.patch) show(ov.patch.raw);
  else out.innerHTML = '<div class="error">Exemple par défaut indisponible dans ce mode.</div>';

  root.querySelector('#f').onsubmit = async e => {
    e.preventDefault();
    const name = root.querySelector('#pkg').value.trim();
    if (!name) return;
    const current = ++request;
    out.innerHTML = '<p class="muted">Calcul en cours…</p>';
    try {
      const r = await getPatch(name.startsWith('npm:') ? name : `npm:${name}`, root.querySelector('#q').value);
      if (alive && current === request) show(r);
    } catch (err) {
      if (alive && current === request) out.innerHTML = `<div class="error">Calcul impossible pour <b>${esc(name)}</b> : nœud inconnu ou données indisponibles.</div>`;
    }
  };
  return () => { alive = false; };
}
