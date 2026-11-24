#!/usr/bin/env python3
"""Génère les visuels SVG du README (animés, thème clair/sombre automatique).

Usage (depuis la racine du dépôt) :
    python scripts/generate_svgs.py

Mettre à jour la roadmap : modifier PROGRESS (en %) puis relancer le script.
Les animations utilisent SMIL et CSS : aucune dépendance, rien à installer.
"""
import re
from datetime import date
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "docs" / "images"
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


# ============================================================ BANNIÈRE
def banner():
    cx, cy = 1030, 150
    sats = [(930, 70), (960, 232), (1120, 82), (1142, 200), (900, 150), (1075, 254), (1092, 40), (985, 26)]
    b = ('<defs><linearGradient id="g1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b1020"/>'
         '<stop offset="1" stop-color="#1b1646"/></linearGradient>'
         '<linearGradient id="g2" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#60a5fa"/>'
         '<stop offset="1" stop-color="#a78bfa"/></linearGradient>'
         '<filter id="bl" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="9"/></filter></defs>'
         '<rect width="1200" height="300" rx="20" fill="url(#g1)"/>')
    for i in range(3):
        b += (f'<circle class="ring" cx="{cx}" cy="{cy}" r="110" fill="none" stroke="{RED}" stroke-width="2" '
              f'style="animation-delay:{i*1.07}s"/>')
    for (x, y) in sats:
        b += f'<line x1="{cx}" y1="{cy}" x2="{x}" y2="{y}" stroke="#475569" stroke-width="1.5"/>'
    for i, (x, y) in enumerate(sats):
        bg = f"-{i*0.6}"
        b += (f'<circle r="4" fill="#fca5a5"><animateMotion dur="4.8s" begin="{bg}s" repeatCount="indefinite" '
              f'keyPoints="0;1;1" keyTimes="0;.55;1" calcMode="linear" path="M{cx},{cy} L{x},{y}"/>'
              f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.55;.56;1" dur="4.8s" begin="{bg}s" '
              f'repeatCount="indefinite"/></circle>')
        b += (f'<circle cx="{x}" cy="{y}" r="8" fill="{BLUE}"><animate attributeName="fill" '
              f'values="{BLUE};{BLUE};{RED};{RED};{BLUE}" keyTimes="0;.55;.6;.9;1" dur="4.8s" begin="{bg}s" '
              f'repeatCount="indefinite"/></circle>')
    b += (f'<circle cx="{cx}" cy="{cy}" r="32" fill="{RED}" opacity=".55" filter="url(#bl)"/>'
          f'<circle class="pulse" cx="{cx}" cy="{cy}" r="20" fill="{RED}"/>')
    b += ('<path d="M120 55 L185 78 V145 C185 195 150 225 120 242 C90 225 55 195 55 145 V78 Z" fill="#111a3a" '
          'stroke="url(#g2)" stroke-width="7" stroke-linejoin="round"/>'
          '<line x1="120" y1="115" x2="95" y2="168" stroke="#64748b" stroke-width="3"/>'
          '<line x1="120" y1="115" x2="145" y2="168" stroke="#64748b" stroke-width="3"/>'
          '<line x1="95" y1="168" x2="145" y2="168" stroke="#64748b" stroke-width="3"/>'
          '<circle cx="120" cy="115" r="11" fill="#a78bfa"/><circle cx="95" cy="168" r="9" fill="#60a5fa"/>'
          '<circle cx="145" cy="168" r="9" fill="#60a5fa"/>')
    b += ('<text x="230" y="135" font-size="76" font-weight="800" fill="#f1f5f9">BlastRadius'
          '<tspan fill="#a78bfa">+</tspan></text>'
          '<text x="232" y="180" font-size="26" fill="#cbd5e1">Protéger l’écosystème open source,</text>'
          '<text x="232" y="213" font-size="26" fill="#cbd5e1">avec moins d’efforts et plus d’impact.</text>')
    x = 232
    for lab in ("Python", "Polars · Parquet", "Neo4j", "igraph", "FastAPI"):
        wd = len(lab) * 8.4 + 28
        b += (f'<rect x="{x}" y="240" width="{wd:.0f}" height="28" rx="14" fill="none" stroke="#475569"/>'
              f'<text x="{x+wd/2:.0f}" y="259" text-anchor="middle" font-size="13.5" fill="#94a3b8">{lab}</text>')
        x += wd + 10
    save("banner.svg", svg(1200, 300, "BlastRadius+", "Bannière animée : une compromission se propage depuis un paquet central.", b, bg=False))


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
    cards = [("K", "Khadija El Basri", "Données et ingestion", ["BigQuery, OSV, Scorecard", "Nettoyage Polars → Parquet", "Qualité des données", "Données historiques"], "J1 · échantillon Parquet"),
             ("S", "Samah Boudallaa", "Graphe, algorithmes, simulation", ["Neo4j et requêtes Cypher", "Métriques et score de risque", "Cascade (Monte Carlo)", "Comparaison des stratégies"], "J2 · 4 stratégies comparées"),
             ("C", "Chaymae El Bahloul", "Visualisation et API", ["API FastAPI", "Graphe interactif Sigma.js", "Animation de la propagation", "Panneau stratégie / budget"], "J3 · démo de bout en bout")]
    b = '<defs>' + marker("a1", "#64748b") + marker("a2", PINK) + '</defs>'
    b += T(30, 46, "L’équipe · 3 rôles, 1 pipeline, des contrats clairs", "tx", 21, 700)
    xs = [30, 455, 880]
    for (o, name, role, items, liv), x in zip(cards, xs):
        c, y = COL[o], 70
        b += f'<rect class="cd" x="{x}" y="{y}" width="290" height="235" rx="16" stroke-width="1.5" style="stroke:{c}"/>'
        b += f'<circle cx="{x+42}" cy="{y+44}" r="25" fill="{c}"/>' + T(x + 42, y + 53, name[0], "", 25, 800, "middle", 'fill="#0b1020"')
        b += T(x + 80, y + 40, name, "tx", 17, 700) + T(x + 80, y + 62, role, "", 12.5, 400, extra=f'fill="{c}"')
        for j, it in enumerate(items):
            b += T(x + 24, y + 112 + j * 26, "• " + it, "t2", 14)
        b += (f'<rect x="{x+24}" y="{y+190}" width="242" height="28" rx="14" fill="none" style="stroke:{c}"/>'
              + T(x + 145, y + 209, "◆ " + liv, "", 13, 600, "middle", f'fill="{c}"'))
    for i, (l1, l2) in enumerate([("Parquet", "packages, edges"), ("JSON", "simulations")]):
        x1, x2, yy = xs[i] + 298, xs[i + 1] - 8, 175
        b += f'<line x1="{x1}" y1="{yy}" x2="{x2}" y2="{yy}" stroke="#64748b" stroke-width="2.5" marker-end="url(#a1)"/>'
        b += dot(f"M{x1},{yy} L{x2},{yy}", 1.6, f"-{i*0.7}", COL["K" if i == 0 else "S"], 5)
        cxm = (x1 + x2) / 2
        b += T(cxm, yy - 18, l1, "tx", 13, 700, "middle") + T(cxm, yy + 24, l2, "mu", 11.5, 400, "middle")
    loop = "M1025,305 C1025,380 175,380 175,305"
    b += f'<path d="{loop}" fill="none" stroke="{PINK}" stroke-width="2" stroke-dasharray="6 5" marker-end="url(#a2)"/>'
    b += dot(loop, 7, 0, PINK, 5)
    b += T(600, 398, "Revue de code croisée en boucle : Khadija → Samah → Chaymae → Khadija", "", 14, 600, "middle", f'fill="{PINK}"')
    save("team.svg", svg(1200, 420, "Équipe BlastRadius+", "Trois rôles reliés par des contrats de données (Parquet puis JSON) et une revue croisée.", b))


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
    banner(); architecture(); cascade(); roadmap(); team(); risk(); strategies()
    print("SVG générés dans", OUT)
