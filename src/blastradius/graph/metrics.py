"""Métriques du graphe réel, calculées avec le même objet Ecosystem que la simulation.

Convention : adj[u] = dépendants de u. Les arêtes du graphe dirigé vont du
dépendant vers sa dépendance, comme dans strategies/selectors.py : le PageRank
est donc élevé pour les paquets dont beaucoup d'autres dépendent (directement ou non).
"""
from pathlib import Path

import igraph as ig
import polars as pl

from blastradius.graph.loader import load_ecosystem


def compute_metrics(eco, ids):
    """Table package_id, dependents_direct, dependencies_direct, pagerank."""
    n = eco.n
    edges = [(v, u) for u in range(n) for v in eco.adj[u]]  # dépendant -> dépendance
    g = ig.Graph(n=n, edges=edges, directed=True)
    return pl.DataFrame({
        "package_id": ids,
        "dependents_direct": g.degree(mode="in"),
        "dependencies_direct": g.degree(mode="out"),
        "pagerank": g.pagerank(directed=True),
    })


def main(data_dir="data/processed_v2", out="results/metrics.parquet"):
    eco, ids = load_ecosystem(data_dir)
    metrics = compute_metrics(eco, ids)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    metrics.write_parquet(out)
    print(metrics.sort("pagerank", descending=True).head(10))
    print(metrics.height, "paquets ->", out)


if __name__ == "__main__":
    main()
