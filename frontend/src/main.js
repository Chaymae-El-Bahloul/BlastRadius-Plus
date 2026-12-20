import "./style.css";
import { icon } from "./graphview.js";
// Charge automatiquement les vues présentes dans src/views (une vue manquante ne casse plus l'interface)
const mods = import.meta.glob("./views/*.js", { eager: true });
const m = (n) =>
  mods[`./views/${n}.js`] ?? {
    render: async (r) => { r.innerHTML = `<div class="error"><b>Vue « ${n} » introuvable.</b><br>Crée le fichier <code>src/views/${n}.js</code></div>`; },
  };
const overview = m("overview"), search = m("search"), toprisk = m("toprisk"),
  cascade = m("cascade"), compare = m("compare"), patch = m("patch");
import { startDemo } from "./demo.js";

const views = {
  overview: { mod: overview, icon: "home", short: "Control Center", title: "Control Center", sub: "Centre de contrôle de l'écosystème npm" },
  search: { mod: search, icon: "nodes", short: "Graph Explorer", title: "Graph Explorer", sub: "Recherche, filtres, dépendants et fiche détaillée" },
  toprisk: { mod: toprisk, icon: "shield", short: "Risques", title: "Analyse des risques", sub: "Classement des paquets par score de risque" },
  cascade: { mod: cascade, icon: "play", short: "Simulation", title: "Simulation Studio", sub: "Cascade de compromission, budget et stratégie d'audit" },
  compare: { mod: compare, icon: "bars", short: "Strategy", title: "Strategy Battle", sub: "Les 4 stratégies face à face, à budget égal" },
  patch: { mod: patch, icon: "refresh", short: "Correctifs", title: "Diffusion des correctifs", sub: "Vitesse d'adoption d'un correctif" },
};

try { const t = localStorage.getItem("theme"); if (t) document.documentElement.dataset.theme = t; } catch {}
const $ = (id) => document.getElementById(id);
const root = $("view");
const keys = Object.keys(views);
let cleanup = null;

$("logo").innerHTML = icon("shield", 38);
$("nav").innerHTML = keys.map((k) => `<a href="#${k}" data-view="${k}">${views[k].short}</a>`).join("");
$("rail").innerHTML = keys.map((k) => `<a href="#${k}" data-view="${k}" title="${views[k].title}">${icon(views[k].icon, 22)}</a>`).join("");
$("date").textContent = new Date().toLocaleDateString("fr-FR", { day: "2-digit", month: "short", year: "numeric" });
setInterval(() => ($("clock").textContent = new Date().toLocaleTimeString("fr-FR")), 1000);

function setSync(ok) {
  $("sync").classList.toggle("off", !ok);
  $("sync").querySelector("span").textContent = ok ? "Données synchronisées" : "API hors ligne";
  $("apistate").textContent = ok ? "En ligne" : "Hors ligne";
  $("apistate").className = ok ? "ok" : "ko";
}

async function show() {
  const key = location.hash.slice(1) in views ? location.hash.slice(1) : "overview";
  const v = views[key];
  document.querySelectorAll("[data-view]").forEach((a) => a.classList.toggle("active", a.dataset.view === key));
  $("title").textContent = v.title;
  $("sub").textContent = v.sub;
  if (cleanup) cleanup();
  cleanup = null;
  root.innerHTML = "";
  try {
    const fn = v.mod.render ?? v.mod.default ?? v.mod.mount ?? v.mod.init ??
      v.mod[Object.keys(v.mod).find((k) => /^(render|show|init|mount|load)/i.test(k) && typeof v.mod[k] === "function")];
    if (typeof fn !== "function") throw new Error(`La vue « ${key} » n'exporte aucune fonction de rendu. Exports trouvés : ${Object.keys(v.mod).join(", ") || "aucun"}`);
    cleanup = (await fn(root)) ?? null;
    setSync(true);
  } catch (err) {
    setSync(false);
    root.innerHTML = `<div class="error"><b>Erreur dans la vue.</b><br><small>${err.message}</small><br><br>Si c'est un problème réseau, lance l'API : <code>uvicorn blastradius.api.main:app --reload</code></div>`;
  }
}

$("refresh").onclick = show;
$("demo")?.addEventListener("click", startDemo);
$("theme").onclick = () => {
  const d = document.documentElement;
  d.dataset.theme = d.dataset.theme === "light" ? "dark" : "light";
  try { localStorage.setItem("theme", d.dataset.theme); } catch {}
  show();
};
window.addEventListener("hashchange", show);
show();
