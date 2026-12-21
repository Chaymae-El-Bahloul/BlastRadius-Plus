"""Données et simulations MOCK, pour que l'interface fonctionne sans attendre Neo4j.

À remplacer plus tard par :
  - les requêtes Cypher de graph/ (Samah)
  - les fichiers JSON de results/ (Samah)
Les noms de fonctions et les formats de retour suivent schemas.py : seul ce fichier changera.
"""

import math
import random
import statistics
from collections import deque

# nom : (vulnérabilité 0-1, sécurité 0-1)
_NODES: dict[str, tuple[float, float]] = {
    "left-pad": (0.2, 0.3),
    "event-stream": (0.9, 0.2),
    "flatmap-stream": (1.0, 0.1),
    "lodash": (0.6, 0.7),
    "ms": (0.3, 0.6),
    "debug": (0.4, 0.7),
    "chalk": (0.2, 0.8),
    "colors": (0.7, 0.3),
    "express": (0.5, 0.8),
    "body-parser": (0.3, 0.7),
    "axios": (0.5, 0.8),
    "react": (0.1, 0.9),
    "webpack": (0.3, 0.8),
    "jest": (0.2, 0.8),
    "ua-parser-js": (0.8, 0.4),
    "request": (0.6, 0.3),
}

# (a, b) = « a dépend de b ». Une compromission de b se propage vers a.
_EDGES: list[tuple[str, str]] = [
    ("event-stream", "flatmap-stream"),
    ("webpack", "event-stream"),
    ("express", "debug"),
    ("express", "body-parser"),
    ("body-parser", "debug"),
    ("debug", "ms"),
    ("webpack", "debug"),
    ("webpack", "lodash"),
    ("webpack", "chalk"),
    ("jest", "chalk"),
    ("jest", "lodash"),
    ("jest", "colors"),
    ("react", "left-pad"),
    ("react", "ua-parser-js"),
    ("request", "lodash"),
    ("request", "debug"),
    ("axios", "debug"),
    ("axios", "ms"),
]

BUDGETS_REAL = [0.001, 0.01, 0.03, 0.05]
BUDGETS_MOCK = [0.06, 0.12, 0.25, 0.40]  # 16 paquets seulement : budgets plus grands
STRATEGIES = ["weighted_risk", "centrality", "popularity", "random"]

_DEPENDENCIES: dict[str, list[str]] = {n: [] for n in _NODES}
_DEPENDENTS: dict[str, list[str]] = {n: [] for n in _NODES}
for _a, _b in _EDGES:
    _DEPENDENCIES[_a].append(_b)
    _DEPENDENTS[_b].append(_a)


def _transitive_dependents(name: str) -> list[str]:
    seen: set[str] = set()
    queue = deque(_DEPENDENTS[name])
    while queue:
        cur = queue.popleft()
        if cur in seen:
            continue
        seen.add(cur)
        queue.extend(_DEPENDENTS[cur])
    return sorted(seen)


_TRANS = {n: _transitive_dependents(n) for n in _NODES}
_MAX_TRANS = max(len(v) for v in _TRANS.values()) or 1


def _risk(name: str) -> float:
    vuln, sec = _NODES[name]
    impact = len(_TRANS[name]) / _MAX_TRANS
    return round(0.5 * impact + 0.3 * vuln + 0.2 * (1 - sec), 4)


_RISK = {n: _risk(n) for n in _NODES}

# Métadonnées MOCK (version, vulnérabilités, correctifs) : à remplacer par OSV / Scorecard
_VERSION = {n: f"1.{i}.0" for i, n in enumerate(_NODES)}


def _vulns(name: str) -> list[dict]:
    vuln, _ = _NODES[name]
    i = list(_NODES).index(name)
    return [
        {"vuln_id": f"MOCK-{name.upper()}-{k + 1}", "severity": round(min(10.0, vuln * 10 - k), 1), "fixed_version": f"1.{i}.{k + 1}"}
        for k in range(round(vuln * 3))
    ]


# ---------- lecture ----------

def _package(name: str) -> dict:
    vuln, sec = _NODES[name]
    return {
        "id": name,
        "ecosystem": "npm",
        "name": name,
        "risk_score": _RISK[name],
        "dependents_direct": len(_DEPENDENTS[name]),
        "dependents_transitive": len(_TRANS[name]),
        "vulnerability": vuln,
        "security": sec,
    }


def get_package(name: str) -> dict | None:
    name = name.removeprefix("npm:")
    if name not in _NODES:
        return None
    return {
        **_package(name),
        "dependencies": _DEPENDENCIES[name],
        "latest_version": _VERSION[name],
        "scorecard": round(_NODES[name][1] * 10, 1),
        "vulnerabilities": _vulns(name),
    }


def get_vulnerabilities(limit: int = 20) -> list[dict]:
    rows = [{**v, "package": n} for n in _NODES for v in _vulns(n)]
    rows.sort(key=lambda r: r["severity"], reverse=True)
    return rows[:limit]


def get_dependents(name: str, transitive: bool = False) -> dict | None:
    name = name.removeprefix("npm:")
    if name not in _NODES:
        return None
    deps = _TRANS[name] if transitive else sorted(_DEPENDENTS[name])
    return {"package": name, "transitive": transitive, "count": len(deps), "dependents": deps}


def top_risk(limit: int = 10) -> list[dict]:
    ranked = sorted(_NODES, key=lambda n: _RISK[n], reverse=True)
    return [_package(n) for n in ranked[:limit]]


def get_graph() -> dict:
    """Graphe complet (nœuds + arêtes) pour l'interface."""
    return {
        "nodes": [
            {
                "id": n,
                "name": n,
                "risk_score": _RISK[n],
                "dependents_transitive": len(_TRANS[n]),
            }
            for n in _NODES
        ],
        "edges": [{"source": a, "target": b} for a, b in _EDGES],
    }


# ---------- simulation (version simplifiée de celle de Samah) ----------

def _ranking(strategy: str, rng: random.Random) -> list[str]:
    names = list(_NODES)
    if strategy == "weighted_risk":
        return sorted(names, key=lambda n: _RISK[n], reverse=True)
    if strategy == "centrality":  # à remplacer par le PageRank sur le graphe inversé
        return sorted(names, key=lambda n: len(_TRANS[n]), reverse=True)
    if strategy == "popularity":
        return sorted(names, key=lambda n: len(_DEPENDENTS[n]), reverse=True)
    return rng.sample(names, len(names))


def _cascade(origin: str, audited: set[str], p: float, rng: random.Random) -> list[list[str]]:
    """Retourne timeline[t] = ensemble des paquets compromis au pas t (cumulé)."""
    if origin in audited:
        return [[]]
    compromised = {origin}
    frontier = [origin]
    timeline = [sorted(compromised)]
    while frontier:
        new: list[str] = []
        for node in frontier:
            for dep in _DEPENDENTS[node]:
                if dep in compromised or dep in audited:
                    continue
                if rng.random() < p:
                    compromised.add(dep)
                    new.append(dep)
        if new:
            timeline.append(sorted(compromised))
        frontier = new
    return timeline


def _mean_ci(values: list[float]) -> tuple[float, float, float]:
    m = statistics.fmean(values)
    if len(values) < 2:
        return m, m, m
    half = 1.96 * statistics.stdev(values) / math.sqrt(len(values))
    return m, max(0.0, m - half), min(1.0, m + half)


def simulate(strategy: str, budget: float, p: float, seed: int, runs: int = 50, source: str | None = None) -> dict:
    rng = random.Random(seed)
    source = source.removeprefix("npm:") if source else None
    k = max(1, math.ceil(budget * len(_NODES)))
    audited = set(_ranking(strategy, rng)[:k])

    vuln_nodes = [n for n in _NODES if _NODES[n][0] > 0]
    weights = [_NODES[n][0] for n in vuln_nodes]

    without, with_audit, protections = [], [], []
    first_origin, first_timeline = "", [[]]
    for i in range(runs):
        origin = source or rng.choices(vuln_nodes, weights=weights)[0]
        seed_i = rng.random()  # mêmes tirages avec et sans audit : comparaison appariée
        n0 = len(_cascade(origin, set(), p, random.Random(seed_i))[-1])
        tl = _cascade(origin, audited, p, random.Random(seed_i))
        n1 = len(tl[-1])
        without.append(n0)
        with_audit.append(n1)
        protections.append(1 - n1 / n0 if n0 else 0.0)
        if i == 0:
            first_origin, first_timeline = origin, tl

    m, lo, hi = _mean_ci(protections)
    return {
        "strategy": strategy,
        "budget": budget,
        "p": p,
        "seed": seed,
        "runs": runs,
        "audited": sorted(audited),
        "origin_example": first_origin,
        "mean_compromised_without_audit": round(statistics.fmean(without), 3),
        "mean_compromised_with_audit": round(statistics.fmean(with_audit), 3),
        "protection": round(m, 4),
        "ci_low": round(lo, 4),
        "ci_high": round(hi, 4),
        "timeline": first_timeline,
    }


def compare(p: float, seed: int, runs: int = 50, budgets: list[float] | None = None) -> dict:
    budgets = budgets or BUDGETS_MOCK
    curves = []
    for s in STRATEGIES:
        pts = []
        for b in budgets:
            r = simulate(s, b, p, seed, runs)
            pts.append(
                {"budget": b, "protection": r["protection"], "ci_low": r["ci_low"], "ci_high": r["ci_high"]}
            )
        curves.append({"strategy": s, "points": pts})
    return {"p": p, "seed": seed, "runs": runs, "curves": curves}


# ---------- diffusion du correctif (RQ2) ----------

def patch_diffusion(package: str, q: float, seed: int) -> dict | None:
    package = package.removeprefix("npm:")
    if package not in _NODES:
        return None
    rng = random.Random(seed)
    delays: list[int] = []
    for _ in _TRANS[package]:
        # q varie d'un paquet à l'autre : quelques paquets très lents = longue traîne
        q_i = max(0.01, q * rng.random() ** 2)
        d = 1
        while rng.random() > q_i and d < 200:
            d += 1
        delays.append(d)
    delays.sort()
    if not delays:
        return {"package": package, "q": q, "seed": seed, "n_adopters": 0,
                "median_delay": 0.0, "p90_delay": 0.0, "delays": []}
    p90 = delays[min(len(delays) - 1, math.ceil(0.9 * len(delays)) - 1)]
    return {
        "package": package,
        "q": q,
        "seed": seed,
        "n_adopters": len(delays),
        "median_delay": float(statistics.median(delays)),
        "p90_delay": float(p90),
        "delays": delays,
    }