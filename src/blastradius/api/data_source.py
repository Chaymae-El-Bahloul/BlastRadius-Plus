"""Source de données de l'API.

Utilise les fichiers de results/ (produits par la simulation de Samah et le traitement de Khadija)
quand ils existent ; sinon, retombe sur les données simulées de mock_data.py.
Si la variable d'environnement BLASTRADIUS_DATA est définie (dossier des Parquet), les données
RÉELLES sont lues et calculées par real_source.py (voir le bloc à la fin du fichier).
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


def get_graph() -> dict:
    return _load("graph.json") or mock.get_graph()


def top_risk(limit: int = 10) -> list[dict]:
    rows = _load("top_risk.json")
    return rows[:limit] if rows else mock.top_risk(limit)


def get_vulnerabilities(limit: int = 20) -> list[dict]:
    rows = _load("vulnerabilities.json")
    return rows[:limit] if rows else mock.get_vulnerabilities(limit)


def compare(p: float, seed: int, runs: int = 50, budgets=None) -> dict:
    return _load("compare.json") or mock.compare(p, seed, runs, budgets)


def patch_diffusion(package: str, q: float, seed: int):
    d = _load("patch_diffusion.json")
    return d if d and d.get("package") == package else mock.patch_diffusion(package, q, seed)


# Pas encore branchés sur des fichiers : restent sur les données simulées (puis Neo4j)
get_package = mock.get_package
get_dependents = mock.get_dependents
simulate = mock.simulate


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


# --- Données réelles : activées par BLASTRADIUS_DATA (dossier des Parquet) ---
if os.environ.get("BLASTRADIUS_DATA"):
    from . import real_source as _real

    get_package = _real.get_package
    get_dependents = _real.get_dependents
    top_risk = _real.top_risk
    get_vulnerabilities = _real.get_vulnerabilities
    get_graph = _real.get_graph
    simulate = _real.simulate
    compare = _real.compare
    patch_diffusion = _real.patch_diffusion