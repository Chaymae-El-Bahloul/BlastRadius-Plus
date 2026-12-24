const STEPS = [
  ['overview', "Vue d'ensemble", "Indicateurs, résultats de référence, graphe des dépendances et avis de sécurité."],
  ['search', 'Graph Explorer', "Cherche un nœud, filtre par centralité et clique sur un nœud pour sa fiche."],
  ['toprisk', 'Nœuds les plus centraux', 'Classement par PageRank relatif, avec les avis connus.'],
  ['cascade', 'Simulation Studio', "Choisis un nœud compromis, une stratégie d'audit et un budget, puis lance la cascade."],
  ['compare', 'Strategy Battle', "Les 4 stratégies d'audit comparées à budget égal."],
  ['patch', 'Diffusion des correctifs', "Vitesse à laquelle les dépendants adoptent un correctif."],
];

export function startDemo() {
  document.getElementById('demo-card')?.remove();
  const card = document.createElement('div');
  card.id = 'demo-card';
  document.body.appendChild(card);
  let i = 0;

  const show = () => {
    const [view, title, text] = STEPS[i];
    location.hash = view;
    card.innerHTML = `<small>DEMO · ÉTAPE ${i + 1} / ${STEPS.length}</small><h4>${title}</h4><p>${text}</p>
      <div><button id="d-next">${i < STEPS.length - 1 ? 'Suivant' : 'Terminer'}</button><button id="d-stop">Arrêter</button></div>`;
    card.querySelector('#d-next').onclick = () => { if (i < STEPS.length - 1) { i++; show(); } else card.remove(); };
    card.querySelector('#d-stop').onclick = () => card.remove();
  };
  show();
}
