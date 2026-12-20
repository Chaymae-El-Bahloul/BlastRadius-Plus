"""Charge les Parquet du graphe réel et construit l'objet Ecosystem de la simulation.

Convention : edges.source_id dépend de edges.target_id,
donc adj[target].append(source) (adj[u] = dépendants de u).
"""
from pathlib import Path

import numpy as np
import polars as pl

from blastradius.simulation.synthetic import Ecosystem

# Pas de données Scorecard : la composante « sécurité » est une CONSTANTE neutre.
# Une constante ne change pas le classement des paquets ; elle ne doit pas être
# présentée comme un vrai score de sécurité.
SECURITY_PLACEHOLDER = 0.5


def load_ecosystem(data_dir="data/processed"):
    """Retourne (Ecosystem, ids) ; ids[i] est le package_id du sommet i."""
    data = Path(data_dir)
    packages = pl.read_parquet(data / "packages.parquet")
    edges = pl.read_parquet(data / "edges.parquet")
    vulns = pl.read_parquet(data / "vulnerabilities.parquet")

    ids = packages["package_id"].unique(maintain_order=True).to_list()
    index = {pid: i for i, pid in enumerate(ids)}

    pairs = edges.select("source_id", "target_id").unique(maintain_order=True)
    known = pl.Series(ids).implode()
    missing = pairs.filter(~pl.col("source_id").is_in(known)
                           | ~pl.col("target_id").is_in(known))
    if missing.height:
        raise ValueError(f"{missing.height} arêtes pointent vers des paquets absents de packages.parquet")

    adj = [[] for _ in ids]
    for s, t in pairs.iter_rows():
        if s != t:  # on ignore les auto-dépendances
            adj[index[t]].append(index[s])

    vuln = np.zeros(len(ids), dtype=bool)
    for pid in vulns["package_id"].unique().to_list():
        if pid in index:
            vuln[index[pid]] = True

    security = np.full(len(ids), SECURITY_PLACEHOLDER)
    return Ecosystem(adj=adj, vuln=vuln, security=security), ids
