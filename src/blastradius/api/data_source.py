"""Source de données de l'API.

Si BLASTRADIUS_DATA est défini : real_source.py uniquement, sans repli (une erreur reste visible).
Sinon :
Utilise les fichiers de results/ (produits par la simulation de Samah et le traitement de Khadija)
quand ils existent ; sinon, retombe sur les données simulées de mock_data.py.
Formats attendus : voir docs/API_CONTRACT.md et results/examples/.
"""

import json
import os
from collections import Counter
from functools import lru_cache
from pathlib import Path

from . import mock_data as mock

RESULTS = Path(os.environ.get("BLASTRADIUS_RESULTS", Path(__file__).resolve().parents[3] / "results"))


def _load(name: str):
    f = RESULTS / name
    if f.is_file():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
    return None


def _real():
    """Module real_source si BLASTRADIUS_DATA est défini, sinon None."""
    if not os.environ.get("BLASTRADIUS_DATA"):
        return None
    from . import real_source

    return real_source


def get_graph() -> dict:
    if real := _real():
        return real.get_graph()
    return _load("graph.json") or mock.get_graph()


def top_risk(limit: int = 10) -> list[dict]:
    if real := _real():
        return real.top_risk(limit)
    rows = _load("top_risk.json")
    return rows[:limit] if rows else mock.top_risk(limit)


def get_vulnerabilities(limit: int = 20) -> list[dict]:
    if real := _real():
        return real.get_vulnerabilities(limit)
    rows = _load("vulnerabilities.json")
    return rows[:limit] if rows else mock.get_vulnerabilities(limit)


def compare(p: float, seed: int, runs: int = 50, budgets=None) -> dict:
    if real := _real():
        return real.compare(p, seed, runs, budgets)
    return _load("compare.json") or mock.compare(p, seed, runs, budgets)


def patch_diffusion(package: str, q: float, seed: int):
    if real := _real():
        return real.patch_diffusion(package, q, seed)
    d = _load("patch_diffusion.json")
    return d if d and d.get("package") == package else mock.patch_diffusion(package, q, seed)


def get_package(package_id: str):
    return (_real() or mock).get_package(package_id)


def get_dependents(package_id: str, transitive: bool = False):
    return (_real() or mock).get_dependents(package_id, transitive)


def simulate(strategy, budget, p, seed, runs=50, source=None):
    return (_real() or mock).simulate(strategy, budget, p, seed, runs, source=source)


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
        "packages_total": len(rows),                          # identifiants, chemins inclus
        "packages": sum(not r["is_path"] for r in rows),      # paquets sans chemins
        "edges": sum(r["dependents"] for r in rows),          # chaque arête compte une fois (dépendants directs)
        "levels": {k: lv.get(k, 0) for k in ("critical", "high", "medium", "low")},
    }