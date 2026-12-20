"""Diffusion d'un correctif (H3) : après la publication d'un correctif pour un paquet,
en combien de pas de temps ses dépendants l'adoptent-ils ?

Modèle (à valider avec le cahier des charges) :
  - à t = 0 le correctif est publié pour le paquet source ;
  - un dépendant devient ÉLIGIBLE dès que l'une de ses dépendances a adopté le correctif
    (il doit attendre que le paquet intermédiaire republie) ;
  - à chaque pas de temps, chaque paquet éligible l'adopte avec la probabilité q.

Convention : adj[u] = liste des dépendants de u (comme la cascade).
Limite : q est constant et supposé. Sans dates de publication réelles, ce modèle montre la FORME
des délais que produit la structure du graphe ; il ne mesure pas les délais réels de npm.

PYTHONPATH=src python -m blastradius.simulation.patch npm:@types/node 0.3 [graine]
"""
import json
import sys
from pathlib import Path

import numpy as np


def diffuse(adj, source, q, rng, max_steps=10_000):
    """Retourne {dépendant: délai en pas de temps} pour tous les dépendants (transitifs) atteints."""
    if not 0 < q <= 1:
        raise ValueError("q doit être dans ]0, 1]")
    delays = {}
    seen = {source}                      # source + paquets déjà éligibles ou ayant adopté
    eligible = [v for v in adj[source]]
    seen.update(eligible)
    t = 0
    while eligible and t < max_steps:
        t += 1
        draws = rng.random(len(eligible)) < q
        still, new = [], []
        for v, adopted in zip(eligible, draws):
            if adopted:
                delays[v] = t
                new.append(v)
            else:
                still.append(v)
        for v in new:
            for w in adj[v]:
                if w not in seen:
                    seen.add(w)
                    still.append(w)      # éligible à partir du pas suivant
        eligible = still
    return delays


def summarize(adj, source, q, seed):
    """Résumé au format de l'API (PatchDiffusionResponse), sans le nom du paquet."""
    delays = sorted(diffuse(adj, source, q, np.random.default_rng(seed)).values())
    arr = np.array(delays, dtype=float)
    return {
        "q": q, "seed": seed, "n_adopters": len(delays),
        "median_delay": float(np.median(arr)) if len(arr) else 0.0,
        "p90_delay": float(np.percentile(arr, 90)) if len(arr) else 0.0,
        "delays": [int(d) for d in delays],
    }


def main(package, q=0.3, seed=42, out="results/patch_diffusion.json"):
    from blastradius.graph.loader import load_ecosystem

    eco, ids = load_ecosystem("data/processed_v2")
    index = {pid: i for i, pid in enumerate(ids)}
    if package not in index:
        raise SystemExit(f"Paquet inconnu : {package}")
    res = summarize(eco.adj, index[package], q, seed)
    res = {"package": package.removeprefix("npm:"), **res}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(res), encoding="utf-8")
    d = np.array(res["delays"])
    print(f"{package} : {res['n_adopters']} dépendants atteints, q={q}")
    print(f"délai médian {res['median_delay']}, p90 {res['p90_delay']}, maximum {d.max() if len(d) else 0}")
    print(f"résultats : {out}")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], float(a[1]) if len(a) > 1 else 0.3, int(a[2]) if len(a) > 2 else 42)
