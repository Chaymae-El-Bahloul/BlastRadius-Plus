"""Sépare l'effet « l'origine est auditée » de l'effet « la propagation est bloquée ».

PYTHONPATH=src python -m blastradius.simulation.origin_check [dossier_parquet]
"""
import sys

import numpy as np

from blastradius.graph.loader import load_ecosystem
from blastradius.simulation.cascade import simulate
from blastradius.strategies.selectors import STRATEGIES, compute_features, select

data = sys.argv[1] if len(sys.argv) > 1 else "data/processed_v2"
eco, ids = load_ecosystem(data)
n, p, runs, seed = eco.n, 0.35, 500, 42
feats = compute_features(eco)
none = np.zeros(n, dtype=bool)

for label, base_attack in (("origines pondérées (0.1 + vulnérable)", 0.1), ("origines uniformes", 1e9)):
    w = base_attack + eco.vuln.astype(float)
    origins = np.random.default_rng(seed).choice(n, size=runs, p=w / w.sum())
    base = np.array([simulate(eco.adj, none, o, p, np.random.default_rng(seed + 1000 + i))[0]
                     for i, o in enumerate(origins)], dtype=float)
    print(f"\n{label} : origines vulnérables {eco.vuln[origins].mean():.0%}, "
          f"compromis moyen sans audit {base.mean():.2f}, en aval seulement {(base - 1).mean():.2f}")
    print(f"{'stratégie':<12}{'budget':>8}{'protection totale':>20}{'protection en aval':>20}{'origine auditée':>17}")
    for s in STRATEGIES:
        for b in (0.01, 0.05):
            k = max(1, round(b * n))
            res, aud_o = [], 0
            for i, o in enumerate(origins):
                ch = select(s, k, feats, n, np.random.default_rng(seed + 5000 + i))
                aud = np.zeros(n, dtype=bool)
                aud[ch] = True
                aud_o += aud[o]
                res.append(simulate(eco.adj, aud, o, p, np.random.default_rng(seed + 1000 + i))[0])
            res = np.array(res, dtype=float)
            down = np.where(res > 0, res - 1, 0.0)
            tot = 1 - res.mean() / base.mean()
            dwn = 1 - down.mean() / max((base - 1).mean(), 1e-9)
            print(f"{s:<12}{b:>8.0%}{tot:>19.1%}{dwn:>19.1%}{aud_o / runs:>17.1%}")
