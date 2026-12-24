"""Source de données de l'API. Trois modes, jamais de repli silencieux sur des données fictives.

- « real »    : BLASTRADIUS_DATA est défini ; tout est calculé par real_source.py sur les Parquet.
- « demo »    : BLASTRADIUS_DEMO=1 ; données simulées de mock_data.py, signalées comme telles.
- « results » : ni l'un ni l'autre ; seuls les fichiers de results/ sont servis, le reste répond 503.
"""

import json
import os
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from . import mock_data as mock

RESULTS = Path(os.environ.get("BLASTRADIUS_RESULTS", Path(__file__).resolve().parents[3] / "results"))
API_NAMES = {"risque": "weighted_risk", "centralite": "centrality",
             "popularite": "popularity", "aleatoire": "random"}


class DataUnavailable(Exception):
    """La réponse demande les Parquet (BLASTRADIUS_DATA)."""


def mode() -> str:
    if os.environ.get("BLASTRADIUS_DATA"):
        return "real"
    return "demo" if os.environ.get("BLASTRADIUS_DEMO") == "1" else "results"


def _load(name: str):
    f = RESULTS / name
    if f.is_file():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
    return None


def _source():
    """real_source ou mock_data ; en mode « results », aucune des deux."""
    m = mode()
    if m == "real":
        from . import real_source

        return real_source
    if m == "demo":
        return mock
    raise DataUnavailable("Indisponible sans les fichiers Parquet : définissez BLASTRADIUS_DATA.")


def _from_results(name: str):
    if mode() == "results" and (d := _load(name)) is not None:
        return d
    return None


def get_graph() -> dict:
    return _from_results("graph.json") or _source().get_graph()


def top_risk(limit: int = 10) -> list[dict]:
    return _source().top_risk(limit)


def get_vulnerabilities(limit: int = 20) -> list[dict]:
    rows = _from_results("vulnerabilities.json")
    return rows[:limit] if rows else _source().get_vulnerabilities(limit)


def compare(p: float, seed: int, runs: int = 50, budgets=None) -> dict:
    return _source().compare(p, seed, runs, budgets)


def patch_diffusion(package: str, q: float, seed: int):
    if mode() == "results":
        name = package.removeprefix("npm:")
        for f in ("patch_diffusion.json", "patch_diffusion_q0.1.json", "patch_diffusion_q0.5.json"):
            d = _load(f)
            if d and (d.get("package"), d.get("q"), d.get("seed")) == (name, q, seed):
                return d
    return _source().patch_diffusion(package, q, seed)


def get_package(package_id: str):
    return _source().get_package(package_id)


def get_dependents(package_id: str, transitive: bool = False):
    return _source().get_dependents(package_id, transitive)


def simulate(strategy, budget, p, seed, runs=50, source=None):
    return _source().simulate(strategy, budget, p, seed, runs, source=source)


def reference():
    """Résultats officiels versionnés (p = 0,35, graine 42, 500 répétitions). Aucun recalcul."""
    runs500, tuning = _load("real_comparison_runs500.json"), _load("risk_tuning.json")
    check = RESULTS / "origin_check.txt"
    if not (runs500 and tuning and check.is_file()):
        return None
    p, budgets = 0.35, ("0.01", "0.05")
    total = {}
    for r in runs500["results"]:
        if r["p"] == p and str(r["budget"]) in budgets:
            v = r["protected_pct"]
            total.setdefault(API_NAMES[r["strategy"]], {})[str(r["budget"])] = {
                "mean": v["mean"], "ci_low": v["ci95"][0], "ci_high": v["ci95"][1]}
    # origin_check.txt : premier bloc = origines pondérées, même protocole que la comparaison
    block = check.read_text(encoding="utf-8").split("origines uniformes")[0]
    downstream = {}
    for s, b, down in re.findall(r"^(\w+)\s+(\d+)%\s+[\d.]+%\s+([\d.]+)%", block, re.M):
        downstream.setdefault(API_NAMES[s], {})[str(int(b) / 100)] = float(down) / 100
    sensitivity = {
        API_NAMES[s]: {b: {"mean": v["mean"], "ci_low": v["ci95"][0], "ci_high": v["ci95"][1]}
                       for b, v in rows.items()}
        for s, rows in tuning["evaluation"].items()}
    return {
        "p": p, "seed": runs500["seed"], "runs": runs500["runs"], "strategies": len(total),
        "nodes": runs500["n_packages"], "edges": runs500["n_edges"],
        "vulnerable": runs500["n_vulnerable"],
        "total": total, "downstream": downstream,
        "sensitivity": {"alpha": tuning["alpha_selected"], "rows": sensitivity},
    }


@lru_cache(maxsize=1)
def _metrics():
    """Lit results/metrics.parquet (package_id, dependents_direct, dependencies_direct, pagerank)."""
    f = RESULTS / "metrics.parquet"
    if not f.is_file():
        return None
    try:
        import polars as pl

        rows = pl.read_parquet(f).to_dicts()
    except ImportError:
        import pandas as pd

        rows = pd.read_parquet(f).to_dict("records")
    pr = sorted(r["pagerank"] for r in rows)
    q = lambda p: pr[min(len(pr) - 1, int(p * len(pr)))]
    q90, q99, q999 = q(0.90), q(0.99), q(0.999)
    top = pr[-1] or 1.0
    out = []
    for r in rows:
        s = float(r["pagerank"])
        name = str(r["package_id"]).removeprefix("npm:")
        out.append({
            "name": name, "pagerank": s, "score": s / top,
            "level": "critical" if s >= q999 else "high" if s >= q99 else "medium" if s >= q90 else "low",
            "dependents": int(r["dependents_direct"]), "dependencies": int(r["dependencies_direct"]),
            "is_path": ">" in name,  # identifiants de type chemin (version + sous-dépendances)
        })
    return out


def top_risk_real(limit: int = 50, include_paths: bool = False):
    """Classement par PageRank (rayon d'impact). None si metrics.parquet est absent."""
    rows = _metrics()
    if rows is None:
        return None
    pool = rows if include_paths else [r for r in rows if not r["is_path"]]
    top = sorted(pool, key=lambda r: r["pagerank"], reverse=True)[: min(limit, 500)]
    lv = Counter(r["level"] for r in rows)
    keep = ("name", "pagerank", "score", "level", "dependents", "dependencies")
    return {
        "source": str(RESULTS / "metrics.parquet"),
        "total": len(rows),
        "plain_packages": sum(not r["is_path"] for r in rows),
        "levels": {k: lv.get(k, 0) for k in ("critical", "high", "medium", "low")},
        "rows": [{k: r[k] for k in keep} for r in top],
    }


def stats():
    """Chiffres globaux de l'écosystème (depuis metrics.parquet). None si absent."""
    rows = _metrics()
    if rows is None:
        return None
    lv = Counter(r["level"] for r in rows)
    return {
        "nodes": len(rows),                                   # identifiants du graphe
        "edges": sum(r["dependents"] for r in rows),          # chaque arête compte une fois (dépendants directs)
        "levels": {k: lv.get(k, 0) for k in ("critical", "high", "medium", "low")},
    }