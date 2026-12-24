#!/usr/bin/env python3
"""Génère les visuels SVG du README (animés, thème clair/sombre automatique).

Usage (depuis la racine du dépôt) :
    python scripts/generate_svgs.py

Mettre à jour la roadmap : modifier PROGRESS (en %) puis relancer le script.
Les animations utilisent SMIL et CSS : aucune dépendance, rien à installer.
"""
import base64
import json
import math
import random
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"
OUT.mkdir(parents=True, exist_ok=True)

START, END = date(2026, 11, 24), date(2027, 1, 18)
TODAY = None  # None = date du jour ; sinon date(2026, 12, 1), par exemple

# Avancement par tâche, en % (0 à 100). À mettre à jour chaque semaine.
PROGRESS = {
    "Cadrage & validation encadrant": 0,
    "Collecte deps.dev · OSV · Scorecard": 0,
    "Nettoyage Polars → Parquet": 0,
    "Neo4j : import & requêtes Cypher": 0,
    "Métriques & score de risque": 0,
    "Cascade, stratégies, Monte Carlo": 0,
    "API FastAPI": 0,
    "Frontend Sigma.js & animation": 0,
    "Validation incidents historiques": 0,
    "Rapport, slides, démo": 0,
}

FONT = "Segoe UI, Helvetica, Arial, sans-serif"
COL = {"K": "#38bdf8", "S": "#a78bfa", "C": "#34d399", "T": "#fbbf24"}
NAME = {"K": "Khadija", "S": "Samah", "C": "Chaymae", "T": "Équipe"}
RED, BLUE, GREEN, PINK = "#f87171", "#60a5fa", "#34d399", "#f472b6"

STYLE = """<style>
svg{--bg:#0b1020;--card:#121a33;--card2:#101733;--tx:#f1f5f9;--t2:#cbd5e1;--mu:#94a3b8;--bd:#2a3563;--gr:#1e293b}
@media (prefers-color-scheme:light){svg{--bg:#ffffff;--card:#f1f5f9;--card2:#f8fafc;--tx:#0f172a;--t2:#334155;--mu:#64748b;--bd:#cbd5e1;--gr:#e2e8f0}}
.bg{fill:var(--bg)}.cd{fill:var(--card);stroke:var(--bd)}.c2{fill:var(--card2)}
.tx{fill:var(--tx)}.t2{fill:var(--t2)}.mu{fill:var(--mu)}.gl{stroke:var(--gr)}.tr{fill:var(--gr)}
.ring{transform-box:fill-box;transform-origin:center;animation:ring 3.2s ease-out infinite}
@keyframes ring{0%{transform:scale(.35);opacity:.8}100%{transform:scale(1.7);opacity:0}}
.pulse{animation:pulse 2.4s ease-in-out infinite}@keyframes pulse{50%{opacity:.4}}
@media (prefers-reduced-motion:reduce){.ring,.pulse{animation:none}}
</style>"""

DARK = {"--bg": "#0b1020", "--card": "#121a33", "--card2": "#101733", "--tx": "#f1f5f9",
        "--t2": "#cbd5e1", "--mu": "#94a3b8", "--bd": "#2a3563", "--gr": "#1e293b"}


def svg(wd, ht, title, desc, body, bg=True):
    rect = f'<rect class="bg" width="{wd}" height="{ht}" rx="18"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wd} {ht}" width="{wd}" height="{ht}" '
            f'role="img" aria-labelledby="t d" font-family="{FONT}"><title id="t">{title}</title>'
            f'<desc id="d">{desc}</desc>{STYLE}{rect}{body}</svg>\n')


def save(name, s):
    s = re.sub(r"&(?!amp;|lt;|gt;|quot;|#)", "&amp;", s)
    (OUT / name).write_text(s, encoding="utf-8")


def T(x, y, txt, cls="tx", size=14, wt=400, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" class="{cls}" font-size="{size}" font-weight="{wt}" '
            f'text-anchor="{anchor}" {extra}>{txt}</text>')


def marker(mid, color):
    return (f'<marker id="{mid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto"><path d="M0 0L10 5L0 10z" fill="{color}"/></marker>')


def dot(path, dur, begin, color, r=4.5):
    return (f'<circle r="{r}" fill="{color}"><animateMotion dur="{dur}s" begin="{begin}s" '
            f'repeatCount="indefinite" path="{path}"/></circle>')


# ============================================================ BANNIÈRE (même identité que le Hero de l'application)
def banner():
    cyan, blue, violet, magenta, teal = "#22d3ee", "#3b82f6", "#8b5cf6", "#ec4899", "#2dd4bf"
    ref = json.loads((ROOT / "results" / "real_comparison_runs500.json").read_text(encoding="utf-8"))
    font = base64.b64encode((ROOT / "frontend/src/fonts/space-grotesk-latin-700-normal.woff2").read_bytes()).decode()
    rnd = random.Random(20261222)
    hubs = [(890, 215), (715, 105), (1095, 100), (1100, 330), (735, 335)]
    nodes = [(x, y, 15 if i == 0 else 9) for i, (x, y) in enumerate(hubs)]
    while len(nodes) < 70:
        a, d = rnd.random() * 2 * math.pi, math.sqrt(rnd.random())
        x, y = 905 + math.cos(a) * d * 275, 215 + math.sin(a) * d * 185
        if all(math.hypot(x - u, y - v) > 30 for u, v, _ in nodes):
            nodes.append((x, y, 2.5 + rnd.random() * 3.5))
    edges, children = [(0, i) for i in range(1, 5)], {}
    for i in range(5, len(nodes)):
        near = min(range(i), key=lambda j: math.hypot(nodes[i][0] - nodes[j][0], nodes[i][1] - nodes[j][1]) * (0.55 if j < 5 else 1))
        edges.append((near, i))
    for u, v in edges:
        children.setdefault(u, []).append(v)
    depth, queue = {1: 0}, [1]                      # propagation depuis un nœud critique
    for u in queue:
        for v in children.get(u, []):
            if v not in depth:
                depth[v] = depth[u] + 1
                queue.append(v)

    def anim(attr, rest, hot, d):
        t = (2.2 + d * 0.6) / 10
        return (f'<animate attributeName="{attr}" values="{rest};{rest};{hot};{hot};{rest}" '
                f'keyTimes="0;{t:.3f};{t + .04:.3f};.86;1" dur="10s" repeatCount="indefinite"/>')

    b = (f'<style>@font-face{{font-family:SG;src:url(data:font/woff2;base64,{font}) format("woff2")}}'
         '.h{font-family:SG,Segoe UI,Arial,sans-serif;font-weight:700}</style>'
         '<defs><radialGradient id="bg" cx=".74" cy=".42" r=".75"><stop offset="0" stop-color="#132768"/>'
         '<stop offset=".62" stop-color="#050b1a"/></radialGradient>'
         '<linearGradient id="name" x1="0" x2="1"><stop offset=".3" stop-color="#fff"/><stop offset="1" stop-color="#93c5fd"/></linearGradient>'
         '<linearGradient id="flow" x1="0" x2="1"><stop offset="0" stop-color="#22d3ee"/><stop offset=".5" stop-color="#3b82f6"/><stop offset="1" stop-color="#a78bfa"/></linearGradient>'
         '<pattern id="grid" width="44" height="44" patternUnits="userSpaceOnUse"><path d="M44 0H0V44" fill="none" stroke="#60a5fa" stroke-opacity=".08"/></pattern>'
         '<filter id="glow" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="5" result="b"/>'
         '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>'
         '<rect width="1200" height="430" rx="22" fill="url(#bg)"/><rect width="1200" height="430" rx="22" fill="url(#grid)"/>')
    for k, (u, v) in enumerate(edges):
        (x1, y1, _), (x2, y2, _) = nodes[u], nodes[v]
        bend = (rnd.random() - .5) * .22
        path = f"M{x1:.0f},{y1:.0f} Q{(x1 + x2) / 2 - (y2 - y1) * bend:.0f},{(y1 + y2) / 2 + (x2 - x1) * bend:.0f} {x2:.0f},{y2:.0f}"
        color = [cyan, blue, violet, teal][k % 4]
        b += f'<path d="{path}" fill="none" stroke="{color}" stroke-width="1.2" opacity=".32"/>'
        if u in depth and v in depth:
            b += f'<path d="{path}" fill="none" stroke="{magenta}" stroke-width="2.2" opacity="0">{anim("opacity", 0, .9, depth[v])}</path>'
        if k % 2 == 0:
            b += (f'<circle r="2.6" fill="{color}" filter="url(#glow)"><animateMotion path="{path}" dur="{2.4 + rnd.random() * 2.6:.1f}s" '
                  f'begin="-{rnd.random() * 4:.1f}s" repeatCount="indefinite"/></circle>')
    for i, (x, y, r) in enumerate(nodes):
        color = cyan if i < 5 else [blue, violet, cyan, teal][i % 4]
        change = anim("fill", color, magenta, depth[i]) if i in depth else ""
        b += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="{color}" filter="url(#glow)">{change}</circle>'
        b += f'<circle cx="{x - r * .25:.0f}" cy="{y - r * .25:.0f}" r="{r * .4:.1f}" fill="#f0fbff"/>'
        if i < 5:
            b += (f'<circle class="ring" cx="{x}" cy="{y}" r="{r + 14}" fill="none" stroke="{magenta if i == 1 else cyan}" '
                  f'stroke-width="1.5" style="animation-delay:{i * .6}s"/>')
    b += (f'<circle cx="62" cy="72" r="5" fill="{magenta}" filter="url(#glow)"/>'
          '<text class="h" x="78" y="77" font-size="13" letter-spacing="3" fill="#7dd3fc">DEPENDENCY RISK INTELLIGENCE · BIG DATA</text>'
          f'<text class="h" x="52" y="160" font-size="78" letter-spacing="-3" fill="url(#name)">BlastRadius<tspan fill="{magenta}">+</tspan></text>'
          '<text class="h" x="56" y="210" font-size="25" fill="#eaf2ff">Understand dependency risk.</text>'
          '<text class="h" x="56" y="244" font-size="25" fill="url(#flow)">Reveal critical paths.</text>'
          '<text class="h" x="56" y="278" font-size="25" fill="#eaf2ff">Prioritize security.</text>')
    fr = lambda n: f"{n:,}".replace(",", " ")
    for i, (value, label) in enumerate([(fr(ref["n_packages"]), "nœuds"), (fr(ref["n_edges"]), "relations"),
                                        (4, "stratégies"), (ref["runs"], "répétitions")]):
        x = [56, 186, 326, 438][i]
        b += f'<text class="h" x="{x}" y="355" font-size="24" fill="#fff">{value}</text><text x="{x}" y="378" font-size="13" fill="#8ea2cc">{label}</text>'
    b += '<text x="1176" y="414" text-anchor="end" font-size="11" fill="#64769f">Réseau illustratif : il ne représente pas les données.</text>'
    save("banner.svg", svg(1200, 430, "BlastRadius+ : Dependency Risk Intelligence",
                           "Un réseau illustratif de dépendances où un risque se propage en magenta depuis un nœud critique.", b, bg=False))


# ============================================================ ARCHITECTURE
def architecture():
    boxes = [
        ("1", "Sources", "deps.dev · OSV · Scorecard", ["Dépendances & versions", "Vulnérabilités (OSV)", "Scores OpenSSF"], "fichiers bruts", "K", "J1 · 7 déc"),
        ("2", "Préparation", "Polars → Parquet", ["Nettoyage", "Transformation", "Schéma des tables"], "4 tables Parquet", "K", "J1 · 7 déc"),
        ("3", "Graphe", "Neo4j + Cypher", ["Modélisation", "Centralité, communautés", "Requêtes Cypher"], "graphe + métriques", "S", "J2 · 21 déc"),
        ("4", "Simulation", "igraph · NetworkX", ["Modèles de cascade", "4 stratégies d’audit", "Monte Carlo"], "résultats JSON", "S", "J2 · 21 déc"),
        ("5", "Visualisation", "FastAPI · Sigma.js", ["API de simulation", "Graphe interactif", "Animation"], "démo web", "C", "J3 · 4 jan"),
    ]
    b = '<defs>' + marker("ar", "#64748b") + '</defs>'
    b += T(30, 48, "Pipeline · de la donnée brute à la simulation interactive", "tx", 21, 700)
    for i, (n, title, tech, bl, out, o, jal) in enumerate(boxes):
        x, y, c = 30 + i * 235, 80, COL[o]
        b += (f'<rect class="cd" x="{x}" y="{y}" width="200" height="232" rx="14" stroke-width="1.5" style="stroke:{c}">'
              f'<animate attributeName="stroke-width" values="1.5;5;1.5;1.5" keyTimes="0;.08;.25;1" dur="6s" '
              f'begin="{i*1.1}s" repeatCount="indefinite"/></rect>')
        b += f'<circle cx="{x+30}" cy="{y+32}" r="15" fill="{c}"/>'
        b += T(x + 30, y + 38, n, "", 16, 800, "middle", 'fill="#0b1020"')
        b += T(x + 16, y + 76, title, "tx", 18, 700) + T(x + 16, y + 98, tech, "", 13, 400, extra=f'fill="{c}"')
        for j, t in enumerate(bl):
            b += T(x + 16, y + 132 + j * 24, "• " + t, "t2", 13.5)
        b += (f'<line x1="{x+16}" y1="{y+192}" x2="{x+184}" y2="{y+192}" class="gl" stroke-width="1"/>')
        b += T(x + 16, y + 214, "Sortie : " + out, "mu", 13, 600)
        b += (f'<rect x="{x+40}" y="{y+250}" width="120" height="26" rx="13" fill="{c}"/>'
              + T(x + 100, y + 268, NAME[o], "", 13, 700, "middle", 'fill="#0b1020"'))
        b += T(x + 100, y + 302, "◆ " + jal, "", 12.5, 600, "middle", f'fill="{PINK}"')
        if i < 4:
            x1, x2, yy = x + 206, x + 229, y + 100
            b += f'<line x1="{x1}" y1="{yy}" x2="{x2}" y2="{yy}" stroke="#64748b" stroke-width="2.5" marker-end="url(#ar)"/>'
            b += dot(f"M{x1},{yy} L{x2},{yy}", 1.4, f"-{i*0.35}", c)
    save("architecture.svg", svg(1200, 400, "Architecture de BlastRadius+",
                                 "Pipeline en 5 étapes avec animation du flux de données et jalons.", b))


# ============================================================ CASCADE
def cascade():
    nodes = {"R": (270, 60, 0), "A": (130, 150, 1), "B": (270, 150, 1), "C": (410, 150, 1), "D": (90, 245, 2),
             "E": (170, 245, 2), "F": (240, 245, 2), "G": (300, 245, 2), "H": (380, 245, 2), "I": (450, 245, 2)}
    edges = [("R", "A"), ("R", "B"), ("R", "C"), ("A", "D"), ("A", "E"), ("B", "F"), ("B", "G"), ("C", "H"), ("C", "I")]
    cyc, tm = 9.0, [0.8, 2.6, 4.4]

    def an(attr, a, z, t):
        f = t / cyc
        return (f'<animate attributeName="{attr}" values="{a};{a};{z};{z};{a}" keyTimes="0;{f:.4f};{f+.004:.4f};.94;1" '
                f'dur="{cyc}s" repeatCount="indefinite"/>')

    def vis(t0, t1=None):
        f0 = t0 / cyc
        if t1 is None:
            return (f'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{f0:.4f};{f0+.004:.4f};.94;1" '
                    f'dur="{cyc}s" repeatCount="indefinite"/>')
        f1 = t1 / cyc
        v0 = "1" if t0 == 0 else "0"
        if t0 == 0:
            return (f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;{f1:.4f};{f1+.004:.4f};1" '
                    f'dur="{cyc}s" repeatCount="indefinite"/>')
        return (f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{f0:.4f};{f0+.004:.4f};{f1:.4f};{f1+.004:.4f};1" '
                f'dur="{cyc}s" repeatCount="indefinite"/>')

    b = T(30, 36, "Pourquoi auditer les bons paquets ? Le modèle de cascade, pas à pas", "tx", 20, 700)
    panels = [(40, "Sans audit : propagation libre", False, ["0 / 10", "1 / 10", "4 / 10", "10 / 10"]),
              (640, "Avec audit du paquet B (nœud central)", True, ["0 / 10", "1 / 10", "3 / 10", "7 / 10"])]
    for px, title, audit, counts in panels:
        b += f'<rect class="cd" x="{px}" y="55" width="520" height="355" rx="16"/>' + T(px + 20, 88, title, "tx", 17, 700)
        ox, oy = px, 110
        wins = [(0, tm[0]), (tm[0], tm[1]), (tm[1], tm[2]), (tm[2], None)]
        for k, (lab, (w0, w1)) in enumerate(zip(counts, wins)):
            b += (f'<text x="{px+20}" y="395" font-size="17" font-weight="700" fill="{RED}" opacity="{1 if k==0 else 0}">'
                  f'Compromis : {lab}{vis(w0, w1) if k < 3 else vis(w0)}</text>')
        for a, c in edges:
            (xa, ya, da), (xc, yc, dc) = nodes[a], nodes[c]
            blocked = audit and "B" in (a, c)
            if blocked:
                b += (f'<line x1="{ox+xa}" y1="{oy+ya}" x2="{ox+xc}" y2="{oy+yc}" stroke="#64748b" stroke-width="2.5" '
                      f'stroke-dasharray="5 4"/>')
            else:
                b += (f'<line x1="{ox+xa}" y1="{oy+ya}" x2="{ox+xc}" y2="{oy+yc}" stroke="#64748b" stroke-width="2.5">'
                      f'{an("stroke", "#64748b", RED, tm[dc])}</line>')
        if audit:
            mx, my = ox + 270, oy + 105
            b += (f'<g opacity="0">{vis(tm[1])}<line x1="{mx-9}" y1="{my-9}" x2="{mx+9}" y2="{my+9}" stroke="{RED}" stroke-width="4" stroke-linecap="round"/>'
                  f'<line x1="{mx-9}" y1="{my+9}" x2="{mx+9}" y2="{my-9}" stroke="{RED}" stroke-width="4" stroke-linecap="round"/></g>')
        for k, (nx, ny, d) in nodes.items():
            X, Y = ox + nx, oy + ny
            if audit and k == "B":
                b += (f'<circle class="ring" cx="{X}" cy="{Y}" r="22" fill="none" stroke="{GREEN}" stroke-width="3"/>'
                      f'<circle cx="{X}" cy="{Y}" r="14" fill="{GREEN}"/>' + T(X + 32, Y + 5, "B audité", "", 14, 700, extra=f'fill="{GREEN}"'))
            elif audit and k in ("F", "G"):
                b += f'<circle cx="{X}" cy="{Y}" r="14" fill="{BLUE}"/>'
            else:
                r = 18 if k == "R" else 14
                b += f'<circle cx="{X}" cy="{Y}" r="{r}" fill="{BLUE}">{an("fill", BLUE, RED, tm[d])}</circle>'
    b += (f'<rect x="300" y="424" width="600" height="34" rx="17" fill="none" stroke="{GREEN}" stroke-width="1.5"/>'
          + T(600, 447, "Un seul audit bien placé : 3 paquets épargnés sur 10 (illustration)", "tx", 15, 600, "middle"))
    lx = 40
    for col, lab in ((BLUE, "Sain / protégé"), (RED, "Compromis"), (GREEN, "Audité (immunisé)")):
        b += f'<circle cx="{lx+7}" cy="486" r="7" fill="{col}"/>' + T(lx + 22, 491, lab, "t2", 13.5)
        lx += 190
    b += T(1160, 491, "La compromission remonte des dépendances vers les dépendants. Boucle de 9 s.", "mu", 12.5, 400, "end")
    save("cascade.svg", svg(1200, 510, "Modèle de cascade animé", "Animation en boucle : propagation libre contre propagation bloquée par l’audit d’un paquet central.", b))


# ============================================================ ROADMAP
def roadmap():
    W, H, x0, cw, rh, y0 = 1200, 700, 300, 110, 40, 130
    weeks = [("S1", "24–30 nov"), ("S2", "1–7 déc"), ("S3", "8–14 déc"), ("S4", "15–21 déc"),
             ("S5", "22–28 déc"), ("S6", "29 déc–4 jan"), ("S7", "5–11 jan"), ("S8", "12–18 jan")]
    tasks = [("Cadrage & validation encadrant", "T", 0, 1, False), ("Collecte deps.dev · OSV · Scorecard", "K", 0, 2, True),
             ("Nettoyage Polars → Parquet", "K", 1, 2, True), ("Neo4j : import & requêtes Cypher", "S", 1.5, 1.5, True),
             ("Métriques & score de risque", "S", 2.5, 1.5, True), ("Cascade, stratégies, Monte Carlo", "S", 3.5, 2.5, True),
             ("API FastAPI", "C", 2, 3, False), ("Frontend Sigma.js & animation", "C", 3, 3.5, False),
             ("Validation incidents historiques", "T", 5.5, 1.5, True), ("Rapport, slides, démo", "T", 6, 2, True)]
    today = TODAY or date.today()
    frac = max(0.0, min(8.0, (today - START).days / 7))
    xt = x0 + frac * cw
    bottom = y0 + len(tasks) * rh
    b = T(24, 40, "Roadmap · 24 novembre 2026 → 18 janvier 2027", "tx", 22, 700)
    done = sum(PROGRESS.get(t[0], 0) for t in tasks) / len(tasks)
    b += T(W - 24, 40, f"Avancement global : {done:.0f} %", "mu", 15, 600, "end")
    b += T(24, 100, "TÂCHE", "mu", 13, 700)
    wk = min(7, int(frac))
    for i, (a, d) in enumerate(weeks):
        x = x0 + i * cw
        b += f'<rect class="{"cd" if i % 2 == 0 else "c2"}" x="{x}" y="66" width="{cw}" height="52" stroke="none"/>'
        b += T(x + cw / 2, 88, a, "tx", 15, 700, "middle") + T(x + cw / 2, 106, d, "mu", 12, 400, "middle")
    b += f'<rect x="{x0+wk*cw}" y="66" width="{cw}" height="{bottom-66}" fill="{PINK}" opacity=".10"/>'
    for i, (label, o, st, ln, crit) in enumerate(tasks):
        y = y0 + i * rh
        if i % 2 == 0:
            b += f'<rect class="c2" x="12" y="{y}" width="{W-24}" height="{rh}" opacity=".8"/>'
        b += T(24, y + 25, label, "tx", 13.5)
    for i in range(9):
        b += f'<line class="gl" x1="{x0+i*cw}" y1="118" x2="{x0+i*cw}" y2="{bottom}" stroke-width="1"/>'
    for i, (label, o, st, ln, crit) in enumerate(tasks):
        y, bx, bw = y0 + i * rh, x0 + st * cw, ln * cw - 4
        pct = PROGRESS.get(label, 0)
        dur = 0.7 + 0.09 * i
        kt = f"0;{0.09*i/dur:.3f};1"
        b += (f'<rect x="{bx}" y="{y+8}" width="{bw}" height="24" rx="6" fill="{COL[o]}">'
              f'<animate attributeName="width" values="0;0;{bw}" keyTimes="{kt}" dur="{dur:.2f}s" fill="freeze"/></rect>')
        if pct:
            b += f'<rect x="{bx}" y="{y+8}" width="{bw*pct/100:.1f}" height="24" rx="6" fill="#000" opacity=".28"/>'
        b += T(bx + 10, y + 25, NAME[o] + (f" · {pct} %" if pct else ""), "", 12, 700, extra='fill="#0b1020"')
        if crit:
            b += f'<circle cx="{bx+bw+10}" cy="{y+20}" r="4.5" fill="{PINK}"/>'
    jal = [(2, "J1 · 7 déc", "échantillon Parquet + Neo4j"), (4, "J2 · 21 déc", "graphe, risque, 4 stratégies"),
           (6, "J3 · 4 jan", "démo de bout en bout"), (8, "J4 · 18 jan", "rendu final")]
    for k, a, d in jal:
        x = x0 + k * cw
        b += (f'<line x1="{x}" y1="118" x2="{x}" y2="{bottom+8}" stroke="{PINK}" stroke-width="2" stroke-dasharray="6 5"/>'
              f'<polygon points="{x},{bottom+6} {x+8},{bottom+15} {x},{bottom+24} {x-8},{bottom+15}" fill="{PINK}"/>')
        b += T(x - 14, bottom + 32, a, "", 13, 700, "end", f'fill="{PINK}"') + T(x - 14, bottom + 50, d, "t2", 12, 400, "end")
    b += (f'<line x1="{xt}" y1="118" x2="{xt}" y2="{bottom+66}" stroke="{PINK}" stroke-width="2.5"/>'
          f'<circle class="pulse" cx="{xt}" cy="118" r="6" fill="{PINK}"/>'
          f'<rect x="{xt-52}" y="{bottom+66}" width="104" height="24" rx="12" fill="{PINK}"/>'
          + T(xt, bottom + 83, "Aujourd’hui", "", 12.5, 700, "middle", 'fill="#0b1020"'))
    lx, ly = 24, H - 50
    for o in ("K", "S", "C", "T"):
        b += f'<rect x="{lx}" y="{ly}" width="14" height="14" rx="3" fill="{COL[o]}"/>' + T(lx + 22, ly + 12, NAME[o], "t2", 13)
        lx += 115
    b += f'<circle cx="{lx+7}" cy="{ly+7}" r="5" fill="{PINK}"/>' + T(lx + 20, ly + 12, "Chemin critique", "t2", 13)
    lx += 140
    b += f'<rect x="{lx}" y="{ly}" width="22" height="14" rx="3" fill="#475569"/><rect x="{lx}" y="{ly}" width="11" height="14" rx="3" fill="#000" opacity=".4"/>'
    b += T(lx + 30, ly + 12, "Zone sombre = avancement", "t2", 13)
    b += T(24, H - 16, "Mise à jour : modifier PROGRESS dans scripts/generate_svgs.py puis relancer le script. Dates à recaler avec la soutenance.", "mu", 12)
    save("roadmap.svg", svg(W, H, "Roadmap BlastRadius+", "Gantt sur 8 semaines avec avancement, jalons, chemin critique et marqueur du jour.", b))


# ============================================================ ÉQUIPE
def team():
    cards = [("#22d3ee", "KB", "Khadija El Basri", "Data Engineering · Big Data · Machine Learning",
              ["Préparation et qualité des données", "Polars et Parquet", "Hadoop HDFS* et PySpark", "Isolation Forest"]),
             ("#a78bfa", "SB", "Samah Boudallaa", "Graph Intelligence",
              ["Graphe de dépendances et Neo4j", "Analyse de propagation", "Simulation et stratégies", "Diffusion des correctifs"]),
             ("#ec4899", "CB", "Chaymae El Bahloul", "Backend et interface",
              ["API FastAPI", "Interface frontend", "Visualisations", "Intégration"])]
    b = ('<rect width="1200" height="400" rx="22" fill="#050b1a"/>'
         + T(36, 48, "Trois contributions complémentaires", "", 23, 700, extra='fill="#f1f5f9"'))
    for i, (c, initials, name, role, items) in enumerate(cards):
        x = 30 + i * 386
        b += (f'<rect x="{x}" y="74" width="368" height="262" rx="18" fill="#0b1430" stroke="{c}" stroke-opacity=".55" stroke-width="1.5"/>'
              f'<rect x="{x + 22}" y="74" width="90" height="3" fill="{c}"/>'
              f'<circle cx="{x + 46}" cy="122" r="24" fill="{c}"/>'
              + T(x + 46, 128, initials, "", 16, 800, "middle", 'fill="#050b1a"')
              + T(x + 82, 129, name, "", 19, 700, extra='fill="#f1f5f9"')
              + T(x + 22, 178, role, "", 13.5, 700, extra=f'fill="{c}"'))
        for j, item in enumerate(items):
            y = 216 + j * 30
            b += f'<circle cx="{x + 27}" cy="{y - 5}" r="4" fill="{c}"/>' + T(x + 42, y, item, "", 15, 400, extra='fill="#cbd5e1"')
    b += T(36, 364, "* HDFS (Docker, NameNode, 2 DataNodes) : environnement local sur une machine.", "", 13, 400, extra='fill="#94a3b8"')
    b += T(36, 385, "Travail partagé : la source de données de l’API (Samah et Chaymae).", "", 13, 400, extra='fill="#94a3b8"')
    save("team.svg", svg(1200, 400, "Équipe BlastRadius+",
                         "Khadija : données, Big Data et apprentissage automatique. Samah : graphe et simulation. Chaymae : API et interface.", b, bg=False))


# ============================================================ SCORE DE RISQUE
def risk():
    inputs = [("Impact", "dépendants transitifs · PageRank inversé", "deps.dev", .80, "w1", COL["K"]),
              ("Vulnérabilité", "nombre et sévérité des avis connus", "OSV", .50, "w2", RED),
              ("Insécurité", "1 − score OpenSSF Scorecard normalisé", "OpenSSF", .70, "w3", COL["T"])]
    b = '<defs>' + marker("ar", "#64748b") + '</defs>'
    b += T(30, 44, "Score de risque : trois signaux, un classement", "tx", 21, 700)
    cx, cy = 640, 200
    for i, (t, d, src, v, w, c) in enumerate(inputs):
        y = 70 + i * 100
        b += f'<rect class="cd" x="30" y="{y}" width="470" height="88" rx="14" style="stroke:{c}" stroke-width="1.5"/>'
        b += T(50, y + 28, t, "tx", 17, 700) + T(50, y + 48, d, "mu", 12.5)
        b += f'<rect x="400" y="{y+12}" width="80" height="22" rx="11" fill="{c}"/>' + T(440, y + 28, src, "", 12, 700, "middle", 'fill="#0b1020"')
        b += f'<rect class="tr" x="50" y="{y+62}" width="300" height="10" rx="5"/>'
        b += (f'<rect x="50" y="{y+62}" width="{300*v:.0f}" height="10" rx="5" fill="{c}"><animate attributeName="width" '
              f'values="0;{300*v:.0f};{300*v:.0f}" keyTimes="0;.35;1" dur="5s" repeatCount="indefinite"/></rect>')
        b += T(366, y + 72, f"exemple {v:.2f}".replace(".", ","), "mu", 12.5) + T(480, y + 72, "× " + w, "", 14, 700, "end", f'fill="{c}"')
        path = f"M500,{y+44} L{cx-66},{cy + (y+44-cy)*0.28:.0f}"
        b += f'<line x1="500" y1="{y+44}" x2="{cx-66}" y2="{cy + (y+44-cy)*0.28:.0f}" stroke="#64748b" stroke-width="2" marker-end="url(#ar)"/>'
        b += dot(path, 2.2, f"-{i*0.7}", c)
    b += (f'<circle class="ring" cx="{cx}" cy="{cy}" r="62" fill="none" stroke="#a78bfa" stroke-width="2"/>'
          f'<circle cx="{cx}" cy="{cy}" r="62" fill="#a78bfa"/>' + T(cx, cy - 2, "risque(p)", "", 20, 800, "middle", 'fill="#0b1020"')
          + T(cx, cy + 22, "dans [0 ; 1]", "", 13, 600, "middle", 'fill="#0b1020"'))
    b += f'<line x1="{cx+66}" y1="{cy}" x2="770" y2="{cy}" stroke="#64748b" stroke-width="2" marker-end="url(#ar)"/>' + dot(f"M{cx+66},{cy} L770,{cy}", 1.4, 0, "#a78bfa")
    b += '<rect class="cd" x="780" y="70" width="390" height="288" rx="14"/>' + T(800, 100, "Top-N à auditer", "tx", 17, 700) + T(800, 120, "classement décroissant (exemple fictif)", "mu", 12.5)
    for i, v in enumerate([1, .88, .76, .63, .5, .38]):
        y = 140 + i * 34
        b += T(800, y + 16, f"#{i+1}", "t2", 13, 700) + f'<rect class="tr" x="836" y="{y+4}" width="250" height="16" rx="8"/>'
        b += (f'<rect x="836" y="{y+4}" width="{250*v:.0f}" height="16" rx="8" fill="#a78bfa"><animate attributeName="width" '
              f'values="0;0;{250*v:.0f};{250*v:.0f}" keyTimes="0;{0.05*i+0.05:.2f};{0.05*i+0.3:.2f};1" dur="5s" repeatCount="indefinite"/></rect>')
    b += T(975, 352, "N = 0,1 % à 5 % des paquets", "mu", 12.5, 600, "middle")
    b += T(30, 392, "risque(p) = w1 · impact(p) + w2 · vulnérabilité(p) + w3 · insécurité(p) · poids choisis par recherche en grille, puis figés avant la validation historique", "mu", 12.5)
    save("risk-score.svg", svg(1200, 410, "Score de risque", "Trois signaux pondérés combinés en un score puis un classement des paquets à auditer.", b))


# ============================================================ STRATÉGIES (forme attendue)
def strategies():
    curves = [("Risque pondéré", [30, 52, 66, 76], "#a78bfa"), ("Centralité", [22, 42, 55, 64], BLUE),
              ("Popularité", [17, 34, 45, 53], GREEN), ("Aléatoire", [8, 18, 26, 32], "#fb923c")]
    X0, X1, Y0, Y1 = 120, 860, 330, 70
    xs = [X0 + i * (X1 - X0) / 3 for i in range(4)]
    yv = lambda v: Y0 - (Y0 - Y1) * v / 100
    b = T(30, 44, "Forme attendue des résultats (hypothèses H1 et H2)", "tx", 21, 700)
    b += f'<rect x="740" y="22" width="430" height="28" rx="14" fill="none" stroke="{PINK}"/>' + T(955, 41, "Illustration : à remplacer par vos courbes mesurées", "", 13, 600, "middle", f'fill="{PINK}"')
    for g in range(0, 101, 20):
        b += f'<line class="gl" x1="{X0}" y1="{yv(g)}" x2="{X1}" y2="{yv(g)}" stroke-width="1"/>' + T(X0 - 12, yv(g) + 4, f"{g} %", "mu", 12, 400, "end")
    for x, lab in zip(xs, ["0,1 %", "1 %", "3 %", "5 %"]):
        b += T(x, Y0 + 24, lab, "t2", 13, 600, "middle")
    b += T((X0 + X1) / 2, Y0 + 50, "Budget d’audit (% des paquets)", "mu", 13, 600, "middle")
    b += T(34, 200, "% de l’écosystème protégé", "mu", 13, 600, "middle", 'transform="rotate(-90 34 200)"')
    for k, (name, vals, c) in enumerate(curves):
        pts = " ".join(f"{x:.0f},{yv(v):.0f}" for x, v in zip(xs, vals))
        b += (f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" '
              f'pathLength="1" stroke-dasharray="1"><animate attributeName="stroke-dashoffset" values="1;0;0" keyTimes="0;.3;1" dur="8s" '
              f'begin="{k*0.25}s" repeatCount="indefinite"/></polyline>')
        for x, v in zip(xs, vals):
            b += f'<circle cx="{x:.0f}" cy="{yv(v):.0f}" r="5" fill="{c}"/>'
        ly = 120 + k * 46
        b += f'<rect x="910" y="{ly}" width="16" height="16" rx="4" fill="{c}"/>' + T(934, ly + 13, name, "tx", 15, 600)
    b += T(910, 320, "H1 : le risque pondéré domine", "mu", 12.5) + T(910, 340, "H2 : rendements décroissants", "mu", 12.5)
    b += T(30, 400, "Courbes concaves : les premiers paquets audités apportent l’essentiel de la protection.", "mu", 12.5)
    save("strategies.svg", svg(1200, 420, "Forme attendue des résultats", "Courbes illustratives de protection en fonction du budget d’audit pour quatre stratégies.", b))


if __name__ == "__main__":
    # architecture, roadmap, risk et strategies ne sont plus régénérés : ils décrivent un plan initial
    # (OSV, Scorecard, courbes attendues) qui ne correspond pas au code. Les fichiers existants sont conservés.
    banner(); cascade(); team()
    print("SVG générés dans", OUT)
