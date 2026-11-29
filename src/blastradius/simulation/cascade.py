"""Modèle de cascade : sain -> compromis ; un paquet audité est immunisé."""
import numpy as np


def simulate(adj, audited, origin, p, rng, keep_steps=False):
    """Propage une compromission depuis `origin`.

    - chaque paquet compromis infecte chacun de ses dépendants sains avec probabilité p ;
    - un paquet audité ne peut pas être infecté et ne transmet pas.

    Retourne (nombre de paquets compromis, étapes). `steps[t]` = nouveaux compromis au pas t
    (liste vide si keep_steps est False).
    """
    if audited[origin]:
        return 0, []
    infected = np.zeros(len(adj), dtype=bool)
    infected[origin] = True
    frontier, total = [origin], 1
    steps = [[origin]] if keep_steps else []
    while frontier:
        nxt = []
        for u in frontier:
            nb = adj[u]
            if not nb:
                continue
            hits = rng.random(len(nb)) < p
            for v, h in zip(nb, hits):
                if h and not infected[v] and not audited[v]:
                    infected[v] = True
                    nxt.append(v)
        total += len(nxt)
        if keep_steps and nxt:
            steps.append(nxt)
        frontier = nxt
    return total, steps
