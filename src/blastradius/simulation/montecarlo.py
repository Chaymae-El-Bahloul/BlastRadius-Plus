"""Comparaison des stratégies à budget égal (Monte Carlo)."""
import numpy as np

from blastradius.simulation.cascade import simulate
from blastradius.strategies.selectors import STRATEGIES, select

BUDGETS = (0.001, 0.01, 0.03, 0.05)


def compare(eco, feats, budgets=BUDGETS, runs=100, p=0.35, seed=42, base_attack=0.1):
    """Pour chaque stratégie et budget : protection moyenne et IC à 95 %.

    protection = 1 - E[compromis avec audit] / E[compromis sans audit]
    Mêmes origines et mêmes tirages aléatoires pour toutes les stratégies (comparaison appariée).
    Origine de l'incident : tout paquet peut être compromis (poids `base_attack`), mais les paquets
    vulnérables le sont bien plus souvent (poids +1). Sans ce poids de base, l'origine serait toujours
    un paquet vulnérable et la stratégie « risque » serait avantagée artificiellement.
    """
    n = eco.n
    w = base_attack + eco.vuln.astype(float)
    origins = np.random.default_rng(seed).choice(n, size=runs, p=w / w.sum())
    none = np.zeros(n, dtype=bool)
    base = np.array([simulate(eco.adj, none, o, p, np.random.default_rng(seed + 1000 + i))[0]
                     for i, o in enumerate(origins)], dtype=float)
    boot = np.random.default_rng(seed + 1).integers(0, runs, (2000, runs))
    out = []
    for s in STRATEGIES:
        for b in budgets:
            k = max(1, round(b * n))
            fixed = None if s == "aleatoire" else select(s, k, feats, n, None)
            inf = []
            for i, o in enumerate(origins):
                chosen = fixed if fixed is not None else select(s, k, feats, n, np.random.default_rng(seed + 5000 + i))
                aud = np.zeros(n, dtype=bool)
                aud[chosen] = True
                inf.append(simulate(eco.adj, aud, o, p, np.random.default_rng(seed + 1000 + i))[0])
            inf = np.array(inf, dtype=float)
            prot = 1 - inf.mean() / base.mean()
            pb = 1 - inf[boot].mean(1) / np.maximum(base[boot].mean(1), 1e-9)
            out.append({"strategy": s, "budget": b, "budget_nodes": k, "runs": runs, "p": p,
                        "protected_pct": {"mean": round(float(prot), 4),
                                          "ci95": [round(float(np.percentile(pb, 2.5)), 4),
                                                   round(float(np.percentile(pb, 97.5)), 4)]}})
    return out
