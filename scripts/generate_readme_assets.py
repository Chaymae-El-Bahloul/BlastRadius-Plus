#!/usr/bin/env python3
"""Génère les visuels du README. Les graphiques lisent results/ ; les schémas sont des illustrations.
Usage, depuis la racine : python scripts/generate_readme_assets.py"""
import json, re
from pathlib import Path
import numpy as np, polars as pl

D = Path("docs/images"); R = Path("results")
for sub in ("architecture", "concepts", "animations", "analytics"):
    (D / sub).mkdir(parents=True, exist_ok=True)
BG, W, G, C, V, A, RED, OK = "#07111F", "#EAF2FA", "#91A4B8", "#38DDF8", "#8B5CF6", "#FFB86B", "#FF647C", "#34D6A6"
esc = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def T(x, y, s, size=18, fill=W, anchor="middle", weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{esc(s)}</text>'
def save(path, body, title, w=960, h=420, note=""):
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="Segoe UI,Arial,sans-serif" role="img" aria-label="{esc(title)}">'
            f'<rect width="{w}" height="{h}" rx="16" fill="{BG}"/>' + T(30, 42, title, 24, W, "start", 700))
    (D / path).write_text(head + body + (T(30, h - 18, note, 15, G, "start") if note else "") + "</svg>", encoding="utf-8")
def box(x, y, w, h, a, b="", col=C):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#0f2038" stroke="{col}" stroke-width="2"/>'
            + T(x + w / 2, y + (h / 2 + 6 if not b else h / 2 - 4), a, 19, W, weight=700) + (T(x + w / 2, y + h / 2 + 20, b, 14, G) if b else ""))
def line(x1, y1, x2, y2, col=C):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="2.5" stroke-dasharray="7 7">'
            '<animate attributeName="stroke-dashoffset" from="14" to="0" dur="1s" repeatCount="indefinite"/></line>')
def node(x, y, label, col=C, r=32, begin=None, on=RED):
    anim = "" if begin is None else f'<animate attributeName="fill" values="#0f2038;#0f2038;{on};{on}" keyTimes="0;{begin};{begin+.05};1" dur="6s" repeatCount="indefinite"/>'
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="#0f2038" stroke="{col}" stroke-width="3">{anim}</circle>' + T(x, y + 6, label, 17)
def flow(path, title, rows, note, h=300):
    b = ""
    for j, row in enumerate(rows):
        n = len(row); w = (900 - (n - 1) * 36) / n; y = 80 + j * 110
        for i, (a, s) in enumerate(row):
            x = 30 + i * (w + 36); b += box(x, y, w, 76, a, s)
            if i: b += line(x - 36, y + 38, x - 2, y + 38)
    save(path, b, title, h=h, note=note)

flow("architecture/architecture-overview.svg", "Architecture du code versionné",
     [[("BigQuery deps.dev","dépendances + GHSA"),("Exports CSV","data/raw"),("Polars","make_dev_sample.py"),("Parquet","3 tables")],
      [("Ecosystem","loader.py"),("Analyses","métriques, ML, simulation"),("FastAPI","port 8001"),("Vite","Sigma.js")]],
     "Parquet alimente Ecosystem. Neo4j est un import séparé : l'API ne l'interroge pas.", 320)
flow("architecture/data-pipeline.svg", "Des sources aux trois tables",
     [[("2 requêtes SQL","extraction manuelle"),("2 CSV","arêtes, avis"),("Nettoyage","nuls, doublons, boucles, « - »"),("3 Parquet","packages, edges, vulns")]],
     "Les requêtes sont exécutées à la main dans BigQuery, puis exportées.", 220)
flow("architecture/application-flow.svg", "Une requête dans l'application",
     [[("Navigateur","6 vues"),("Proxy Vite","/api"),("FastAPI","routes.py"),("real_source.py","calcul à la demande")]],
     "Sans BLASTRADIUS_DATA : résultats officiels seuls. Données fictives uniquement en mode démo.", 220)
save("concepts/dependency-network.svg", line(250,200,450,200)+line(530,200,730,200)+line(250,110,455,180)
     + node(210,200,"app-a",r=40)+node(490,200,"lib-b",r=40)+node(770,200,"lib-c",r=40)+node(210,100,"app-d",r=36)
     + T(350,190,"dépend de →",15,G)+T(630,190,"dépend de →",15,G), "Graphe de dépendances (exemple fictif)", h=300,
     note="app-a dépend indirectement de lib-c.")
save("animations/dependency-propagation.svg", line(250,200,450,200)+line(530,200,730,200)+line(250,110,455,180)
     + node(210,200,"app-a",r=40,begin=.5)+node(490,200,"lib-b",r=40,begin=.3)+node(770,200,"lib-c",r=40,begin=.1)+node(210,100,"app-d",r=36,begin=.5),
     "Compromission : elle remonte vers les dépendants", h=300, note="Illustration. Dans la simulation, chaque transmission a une probabilité p.")
save("animations/patch-diffusion.svg", line(250,170,450,170)+line(530,170,730,170)
     + node(210,170,"app",r=40,begin=.6,on=OK)+node(490,170,"lib",r=40,begin=.35,on=OK)+node(770,170,"source",r=40,begin=.1,on=OK),
     "Correctif : adoption pas à pas", h=260, note="Illustration. Chaque nœud éligible adopte avec la probabilité q.")
flow("animations/pipeline-flow.svg", "Circulation des données", [[("Sources",""),("Préparation",""),("Parquet",""),("Analyses",""),("API + UI","")]], "", 190)
rng = np.random.default_rng(1)
pts = "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="5" fill="{C}"/>' for x, y in rng.normal((300,220),(70,45),(90,2)))
save("concepts/isolation-forest.svg", pts + node(780,110,"",RED,9) + line(600,70,600,340,V) + line(600,200,930,200,V) + T(780,160,"isolé en 2 coupes",17,RED),
     "Isolation Forest : un profil rare s'isole vite", note="Illustration. Atypique ne signifie pas vulnérable.")
flow("concepts/monte-carlo.svg", "Un scénario Monte Carlo, répété",
     [[("Origine","poids 0,1 (+1 si GHSA)"),("Audit","k nœuds immunisés"),("Cascade","probabilité p"),("Mesure","moyenne + IC 95 %")]], "Mêmes origines et graines pour les quatre stratégies.", 220)

def bars(path, title, groups, series, vmax, note, fmt="{:.0f}"):
    b = ""; H = 270; y0 = 360
    for t in range(5):
        v = vmax * t / 4; y = y0 - H * t / 4
        b += f'<line x1="70" x2="930" y1="{y}" y2="{y}" stroke="#91A4B833"/>' + T(60, y + 5, f"{v:.0f}", 13, G, "end")
    gw = 860 / len(groups); bw = gw * .8 / len(series)
    for i, g in enumerate(groups):
        for k, (name, vals, col) in enumerate(series):
            x = 70 + i * gw + gw * .1 + k * bw; h = H * vals[i] / vmax
            b += f'<rect x="{x}" y="{y0-h}" width="{bw-4}" height="{h}" rx="4" fill="{col}"/>' + T(x + bw / 2 - 2, y0 - h - 6, fmt.format(vals[i]), 13)
        b += T(70 + i * gw + gw / 2, 385, g, 15)
    for k, (name, _, col) in enumerate(series):
        b += f'<rect x="{70+k*190}" y="62" width="14" height="14" fill="{col}"/>' + T(92 + k * 190, 74, name, 14, G, "start")
    save(path, b, title, h=430, note=note)

tot = json.loads((R / "real_comparison_runs500.json").read_text())["results"]
get = lambda s, b: next(r["protected_pct"]["mean"] * 100 for r in tot if r["strategy"] == s and r["budget"] == b and r["p"] == .35)
BD = [.001, .01, .03, .05]; S = [("risque","Risque pondéré",V),("centralite","Centralité",C),("popularite","Popularité",A),("aleatoire","Aléatoire",G)]
bars("analytics/audit-strategies.svg", "Protection TOTALE (%) selon le budget", ["0,1 %","1 %","3 %","5 %"], [(n,[get(s,b) for b in BD],c) for s,n,c in S], 100, "p = 0,35 ; 500 répétitions ; origine comprise.")
oc = (R / "origin_check.txt").read_text().split("origines uniformes")[0]
down = {(m[0], m[1]): float(m[2]) for m in re.findall(r"^(\w+)\s+(\d)%\s+[\d.]+%\s+([\d.]+)%", oc, re.M)}
bars("analytics/simulation-results.svg", "Protection EN AVAL (%), formule du cahier", ["budget 1 %","budget 5 %"], [(n,[down[(s,"1")],down[(s,"5")]],c) for s,n,c in S], 100, "p = 0,35 ; 500 répétitions ; origine exclue. Source : origin_check.txt (sans intervalles).")
m = pl.read_parquet(R / "metrics.parquet").sort("pagerank", descending=True).head(5)
bars("analytics/graph-metrics.svg", "Top 5 PageRank : dépendants directs", [x.removeprefix("npm:") for x in m["package_id"]], [("dépendants directs", m["dependents_direct"].to_list(), C)], 6000, "Échantillon partiel. Source : metrics.parquet.")
ps = [json.loads((R / f).read_text()) for f in ("patch_diffusion_q0.1.json","patch_diffusion.json","patch_diffusion_q0.5.json")]
bars("analytics/patch-delays.svg", "Diffusion d'un correctif de @types/node (pas)", ["q = 0,1","q = 0,3","q = 0,5"],
     [("médiane",[p["median_delay"] for p in ps],OK),("p90",[p["p90_delay"] for p in ps],A),("maximum",[max(p["delays"]) for p in ps],RED)], 100, "1 638 dépendants ; graine 42. Des pas simulés, pas des jours.")
