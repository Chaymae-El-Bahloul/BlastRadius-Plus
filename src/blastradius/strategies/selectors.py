"""Les 4 stratégies d'audit : choisir k paquets à auditer."""
import networkx as nx
import numpy as np

STRATEGIES = ("risque", "centralite", "popularite", "aleatoire")


def _pct(x):
    """Rang normalisé dans [0, 1] (robuste aux distributions très asymétriques)."""
    return x.argsort().argsort() / max(len(x) - 1, 1)


def compute_features(eco, seed=0):
    """Scores par paquet pour chaque stratégie déterministe."""
    n = eco.n
    rng = np.random.default_rng(seed)
    g = nx.DiGraph()
    g.add_nodes_from(range(n))
    g.add_edges_from((v, u) for u in range(n) for v in eco.adj[u])  # dépendant -> dépendance
    pr = nx.pagerank(g)                                           # fort pour les paquets très en amont
    pagerank = np.array([pr[i] for i in range(n)])
    direct = np.array([len(a) for a in eco.adj], dtype=float)
    return {
        "centralite": pagerank,
        "popularite": direct * rng.lognormal(0, 0.8, n),           # téléchargements ~ dépendants bruités
        "risque": 0.5 * _pct(pagerank) + 0.3 * eco.vuln + 0.2 * (1 - eco.security),
    }


def select(strategy, k, feats, n, rng):
    """Indices des k paquets audités."""
    if strategy == "aleatoire":
        return rng.choice(n, size=k, replace=False)
    return np.argsort(-feats[strategy])[:k]
