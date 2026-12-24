import "./style.css";
import { icon } from "./graphview.js";
import * as overview from "./views/overview.js";
import * as search from "./views/search.js";
import * as toprisk from "./views/toprisk.js";
import * as cascade from "./views/cascade.js";
import * as compare from "./views/compare.js";
import * as patch from "./views/patch.js";
import { startDemo } from "./demo.js";
import { api, getMode, DEMO } from "./api.js";

const views = {
  overview: { mod: overview, icon: "home", short: "Control Center", title: "Control Center", sub: "Vue d'ensemble de l'échantillon npm analysé" },
  search: { mod: search, icon: "nodes", short: "Graph Explorer", title: "Graph Explorer", sub: "Recherche, filtres, dépendants et fiche détaillée" },
  toprisk: { mod: toprisk, icon: "shield", short: "Centralité", title: "Nœuds les plus centraux", sub: "Classement par PageRank relatif (rayon d'impact structurel)" },
  cascade: { mod: cascade, icon: "play", short: "Simulation", title: "Simulation Studio", sub: "Cascade de compromission, budget et stratégie d'audit" },
  compare: { mod: compare, icon: "bars", short: "Strategy", title: "Strategy Battle", sub: "Résultats de référence et comparaison en direct des 4 stratégies" },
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

const MODES = {
  real: ["Données réelles", "Échantillon npm (Parquet)", ""],
  results: ["Résultats seuls, sans Parquet", "Fichiers officiels de results/", "warn"],
  demo: ["DÉMO : données fictives", "Fictives (démonstration)", "warn"],
};

async function setSync(ok) {
  let mode = DEMO ? "demo" : null;
  if (ok && !mode) mode = await getMode().catch(() => null);
  const [label, data, cls] = MODES[mode] ?? ["Erreur API", "Indisponibles", "off"];
  $("sync").className = `pill ${ok ? cls : "off"}`;
  $("sync").querySelector("span").textContent = ok ? label : "Erreur API";
  $("datastate").textContent = data;
  $("apistate").textContent = DEMO ? "Non utilisée" : ok ? "En ligne" : "Erreur";
  $("apistate").className = ok ? "ok" : "ko";
}

async function show() {
  const key = location.hash.slice(1) in views ? location.hash.slice(1) : "overview";
  const v = views[key];
  document.querySelectorAll("[data-view]").forEach((a) => a.classList.toggle("active", a.dataset.view === key));
  document.body.dataset.view = key;
  $("title").textContent = v.title;
  $("sub").textContent = v.sub;
  if (cleanup) cleanup();
  cleanup = null;
  root.innerHTML = '<p class="muted">Chargement des données…</p>';
  try {
    cleanup = (await v.mod.render(root)) ?? null;
    setSync(true);
  } catch (err) {
    setSync(false);
    root.innerHTML = `<div class="error"><b>Impossible de charger les données.</b><br>
      Lance l'API avec : <code>uvicorn blastradius.api.main:app --reload --app-dir src --port 8001</code><br><small></small></div>`;
    root.querySelector("small").textContent = err.message;
  }
}

$("refresh").onclick = () => { api.refresh(); show(); };
$("demo")?.addEventListener("click", startDemo);
$("theme").onclick = () => {
  const d = document.documentElement;
  d.dataset.theme = d.dataset.theme === "light" ? "dark" : "light";
  try { localStorage.setItem("theme", d.dataset.theme); } catch {}
  show();
};
window.addEventListener("hashchange", show);
show();
