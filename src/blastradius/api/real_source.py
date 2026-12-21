"""Source de données RÉELLES de l'API : lit les Parquet (dossier BLASTRADIUS_DATA) et calcule à la demande.

Choix à connaître (à reprendre dans le rapport) :
  - risk_score = PageRank / PageRank maximal (rayon d'impact, pas un score de sécurité) ;
  - vulnerability = 1.0 si le paquet a au moins un avis GHSA, sinon 0.0 ;
  - security, scorecard, latest_version, fixed_version : None (aucune donnée Scorecard ni de version) ;
  - « compromis » = paquets compromis EN AVAL de l'origine (l'origine n'est pas comptée) ;
  - listes tronquées : dépendants (500), paquets audités (200), étapes de la timeline (100 par étape).
"""
import os
import threading
from collections import deque
from functools import lru_cache
from pathlib import Path

import numpy as np
import polars as pl

from blastradius.graph.loader import load_ecosystem
from blastradius.simulation.cascade import simulate as _cascade
from blastradius.simulation.patch import summarize as _patch_summary
from blastradius.strategies.selectors import _pct, compute_features, select

STRATEGIES = {"weighted_risk": "risque", "centrality": "centralite",
              "popularity": "popularite", "random": "aleatoire"}
MAX_DEPENDENTS, MAX_AUDITED, MAX_STEP = 500, 200, 100


def _data_dir():
    return Path(os.environ.get("BLASTRADIUS_DATA", "data/processed_v2"))


class _State:
    pass


@lru_cache(maxsize=1)
def _load_state():
    s = _State()
    s.eco, s.ids = load_ecosystem(_data_dir())
    s.index = {pid: i for i, pid in enumerate(s.ids)}
    s.names = [pid.removeprefix("npm:") for pid in s.ids]
    n = s.eco.n
    s.deps = [[] for _ in range(n)]                      # dépendances de chaque paquet
    for u in range(n):
        for v in s.eco.adj[u]:
            s.deps[v].append(u)
    s.feats = compute_features(s.eco)
    s.pagerank = s.feats["centralite"]
    s.top = float(s.pagerank.max()) or 1.0
    vul = pl.read_parquet(_data_dir() / "vulnerabilities.parquet")
    s.vulns = {}
    for r in vul.iter_rows(named=True):
        s.vulns.setdefault(r["package_id"], []).append(r)
    return s


_LOCK = threading.Lock()


def _state():
    """Le verrou évite que les premières requêtes simultanées chargent chacune les Parquet."""
    with _LOCK:
        return _load_state()


_state.cache_clear = _load_state.cache_clear


def _find(package_id):
    s = _state()
    for key in (package_id, "npm:" + package_id):
        if key in s.index:
            return s.index[key]
    return None


@lru_cache(maxsize=4096)
def _transitive(i):
    adj = _state().eco.adj
    seen = {i}
    queue = deque([i])
    while queue:
        for v in adj[queue.popleft()]:
            if v not in seen:
                seen.add(v)
                queue.append(v)
    return len(seen) - 1


def _package(i):
    s = _state()
    return {"id": s.ids[i], "ecosystem": "npm", "name": s.names[i],
            "risk_score": float(s.pagerank[i] / s.top),
            "dependents_direct": len(s.eco.adj[i]), "dependents_transitive": _transitive(i),
            "vulnerability": 1.0 if s.ids[i] in s.vulns else 0.0, "security": None}


def get_package(package_id):
    i = _find(package_id)
    if i is None:
        return None
    s = _state()
    cvss = lambda r: None if r.get("cvss3_score") is None else float(r["cvss3_score"])
    return {**_package(i), "dependencies": [s.names[v] for v in s.deps[i]],
            "latest_version": None, "scorecard": None,
            "vulnerabilities": [{"vuln_id": r["advisory_id"], "severity": cvss(r), "fixed_version": None}
                                for r in s.vulns.get(s.ids[i], [])]}


def get_dependents(package_id, transitive=False):
    i = _find(package_id)
    if i is None:
        return None
    s = _state()
    if transitive:
        seen, queue = {i}, deque([i])
        while queue:
            for v in s.eco.adj[queue.popleft()]:
                if v not in seen:
                    seen.add(v)
                    queue.append(v)
        found = [v for v in seen if v != i]
    else:
        found = list(s.eco.adj[i])
    found.sort(key=lambda v: -s.pagerank[v])
    return {"package": s.names[i], "transitive": bool(transitive), "count": len(found),
            "dependents": [s.names[v] for v in found[:MAX_DEPENDENTS]]}


def top_risk(limit=10):
    s = _state()
    order = np.argsort(-s.pagerank)[:limit]
    return [_package(int(i)) for i in order]


def get_vulnerabilities(limit=20):
    s = _state()
    rows = [(r, pid) for pid, rs in s.vulns.items() for r in rs]
    rows.sort(key=lambda x: -(x[0].get("cvss3_score") or -1))
    return [{"vuln_id": r["advisory_id"], "package": pid.removeprefix("npm:"),
             "severity": None if r.get("cvss3_score") is None else float(r["cvss3_score"]),
             "fixed_version": None} for r, pid in rows[:limit]]


def get_graph(top=40, per_node=3):
    """Les paquets les plus influents et leurs dépendants les plus influents."""
    s = _state()
    keep = {int(i) for i in np.argsort(-s.pagerank)[:top]}
    for i in list(keep):
        deps = sorted(s.eco.adj[i], key=lambda v: -s.pagerank[v])[:per_node]
        keep.update(deps)
    nodes = [{"id": s.ids[i], "name": s.names[i], "risk_score": float(s.pagerank[i] / s.top),
              "dependents_transitive": _transitive(i)} for i in sorted(keep)]
    edges = [{"source": s.ids[v], "target": s.ids[u]}
             for u in keep for v in s.eco.adj[u] if v in keep]      # source DEPENDS_ON target
    return {"nodes": nodes, "edges": edges}


def simulate(strategy, budget, p, seed, runs, source=None):
    s = _state()
    eco, n = s.eco, s.eco.n
    k = max(1, round(budget * n))
    audited = select(STRATEGIES[strategy], k, s.feats, n, np.random.default_rng(seed + 5000))
    aud = np.zeros(n, dtype=bool)
    aud[audited] = True
    none = np.zeros(n, dtype=bool)
    if source is not None:
        i = _find(source)
        if i is None:
            raise KeyError(source)
        origins = np.full(runs, i)
    else:
        w = 0.1 + eco.vuln.astype(float)
        origins = np.random.default_rng(seed).choice(n, size=runs, p=w / w.sum())
    base, with_ = [], []
    for r, o in enumerate(origins):
        b = _cascade(eco.adj, none, o, p, np.random.default_rng(seed + 1000 + r))[0]
        a = _cascade(eco.adj, aud, o, p, np.random.default_rng(seed + 1000 + r))[0]
        base.append(b - 1 if b > 0 else 0.0)
        with_.append(a - 1 if a > 0 else 0.0)
    base, with_ = np.array(base, dtype=float), np.array(with_, dtype=float)
    prot = 1 - with_.mean() / base.mean() if base.mean() > 0 else 0.0
    boot = np.random.default_rng(seed + 1).integers(0, runs, (1000, runs))
    pb = 1 - with_[boot].mean(1) / np.maximum(base[boot].mean(1), 1e-9)
    ex = int(np.argmax(base))            # l'exécution montrée : celle dont la cascade sans audit est la plus grande
    _, steps = _cascade(eco.adj, aud, origins[ex], p, np.random.default_rng(seed + 1000 + ex), keep_steps=True)
    return {"strategy": strategy, "budget": budget, "p": p, "seed": seed, "runs": runs,
            "audited": [s.ids[int(i)] for i in audited[:MAX_AUDITED]],
            "origin_example": s.ids[int(origins[ex])],
            "mean_compromised_without_audit": float(base.mean()),
            "mean_compromised_with_audit": float(with_.mean()),
            "protection": float(prot),
            "ci_low": float(np.percentile(pb, 2.5)), "ci_high": float(np.percentile(pb, 97.5)),
            "timeline": [[s.ids[int(i)] for i in step[:MAX_STEP]] for step in steps]}


def patch_diffusion(package, q, seed):
    i = _find(package)
    if i is None:
        return None
    return {"package": _state().names[i], **_patch_summary(_state().eco.adj, i, q, seed)}


def compare(p, seed, runs=50, budgets=None):
    """Résultat gardé en mémoire : le calcul est long sur le graphe complet."""
    return _compare(str(_data_dir()), p, seed, runs, tuple(budgets) if budgets else None)


@lru_cache(maxsize=8)
def _compare(data_dir, p, seed, runs, budgets):
    """Courbes protection (en aval) contre budget pour les 4 stratégies, mêmes origines pour toutes."""
    s = _state()
    eco, n = s.eco, s.eco.n
    budgets = tuple(budgets) if budgets else (0.001, 0.01, 0.03, 0.05)
    w = 0.1 + eco.vuln.astype(float)
    origins = np.random.default_rng(seed).choice(n, size=runs, p=w / w.sum())
    none = np.zeros(n, dtype=bool)

    def down(aud, r, o):
        t = _cascade(eco.adj, aud, o, p, np.random.default_rng(seed + 1000 + r))[0]
        return t - 1 if t > 0 else 0.0

    base = np.array([down(none, r, o) for r, o in enumerate(origins)])
    boot = np.random.default_rng(seed + 1).integers(0, runs, (1000, runs))
    curves = []
    for api_name, name in STRATEGIES.items():
        points = []
        for b in budgets:
            k = max(1, round(b * n))
            fixed = None if name == "aleatoire" else select(name, k, s.feats, n, None)
            inf = []
            for r, o in enumerate(origins):
                chosen = fixed if fixed is not None else select(name, k, s.feats, n, np.random.default_rng(seed + 5000 + r))
                aud = np.zeros(n, dtype=bool)
                aud[chosen] = True
                inf.append(down(aud, r, o))
            inf = np.array(inf)
            prot = 1 - inf.mean() / base.mean() if base.mean() > 0 else 0.0
            pb = 1 - inf[boot].mean(1) / np.maximum(base[boot].mean(1), 1e-9)
            points.append({"budget": b, "protection": float(prot),
                           "ci_low": float(np.percentile(pb, 2.5)), "ci_high": float(np.percentile(pb, 97.5))})
        curves.append({"strategy": api_name, "points": points})
    return {"p": p, "seed": seed, "runs": runs, "curves": curves}
