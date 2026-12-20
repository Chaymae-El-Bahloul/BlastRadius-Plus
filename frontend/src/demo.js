// Mode démo : visite guidée de l'interface
const STEPS = [
  { view: "overview", t: "Control Center", d: "Vue d'ensemble : score de protection, paquets à auditer et graphe des dépendances npm." },
  { view: "search", t: "Graph Explorer", d: "Recherche un paquet, filtre par risque et ouvre sa fiche avec ses dépendants." },
  { view: "toprisk", t: "Analyse des risques", d: "Classement des paquets par score de risque, avec les alertes critiques et élevées." },
  { view: "cascade", t: "Simulation Studio", d: "Simulation Monte Carlo : on compromet un paquet et on regarde la cascade.", run: true },
  { view: "compare", t: "Strategy Battle", d: "Les 4 stratégies d'audit comparées à budget égal." },
  { view: "patch", t: "Diffusion des correctifs", d: "Vitesse d'adoption d'un correctif selon trois rythmes." },
];

export function startDemo() {
  document.getElementById("demo-card")?.remove();
  let i = 0;
  const card = document.createElement("div");
  card.id = "demo-card";
  document.body.appendChild(card);
  const close = () => card.remove();
  function draw() {
    const s = STEPS[i];
    location.hash = s.view;
    card.innerHTML = `<small>DÉMO ${i + 1}/${STEPS.length}</small><h4>${s.t}</h4><p>${s.d}</p>
      <div><button id="dp" ${i === 0 ? "disabled" : ""}>←</button><button id="dn" class="demo-btn">${i < STEPS.length - 1 ? "Suivant →" : "Terminer"}</button><button id="dx">✕</button></div>`;
    card.querySelector("#dp").onclick = () => { i--; draw(); };
    card.querySelector("#dn").onclick = () => (i < STEPS.length - 1 ? (i++, draw()) : close());
    card.querySelector("#dx").onclick = close;
    if (s.run) setTimeout(() => document.getElementById("run")?.click(), 900);
  }
  draw();
}
export default startDemo;
