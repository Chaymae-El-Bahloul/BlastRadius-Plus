"""Écosystème synthétique de paquets (attachement préférentiel).

Convention : adj[u] = liste des paquets qui DÉPENDENT de u.
Une compromission de u peut donc se propager vers adj[u].
"""
from dataclasses import dataclass

import numpy as np


@dataclass
class Ecosystem:
    adj: list              # adj[u] = dépendants de u
    vuln: np.ndarray       # bool : paquet avec une vulnérabilité connue
    security: np.ndarray   # float dans [0, 1] : 1 = très sûr (comme un score Scorecard normalisé)

    @property
    def n(self) -> int:
        return len(self.adj)

    @property
    def n_edges(self) -> int:
        return sum(len(a) for a in self.adj)


def make_ecosystem(n=5000, m=3, p_vuln=0.08, seed=0) -> Ecosystem:
    """Chaque nouveau paquet dépend de m paquets existants, choisis avec une
    probabilité proportionnelle à leur nombre de dépendants + 1 : quelques
    paquets deviennent très centraux, comme dans npm."""
    rng = np.random.default_rng(seed)
    adj = [[] for _ in range(n)]
    pool = list(range(m))
    for i in range(m, n):
        deps = set()
        while len(deps) < m:
            deps.add(pool[rng.integers(len(pool))])
        for d in deps:
            adj[d].append(i)
            pool.append(d)
        pool.append(i)
    return Ecosystem(adj=adj, vuln=rng.random(n) < p_vuln, security=rng.beta(2, 2, n))
