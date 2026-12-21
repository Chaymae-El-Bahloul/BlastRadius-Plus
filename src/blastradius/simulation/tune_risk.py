"""Réglage du score de risque sur des graines de RÉGLAGE, puis évaluation sur d'AUTRES graines.

risque(alpha) = alpha * rang_pagerank + (1 - alpha) * vulnérable
(la composante sécurité est constante : elle ne change pas le classement, on l'omet)

Protocole, fixé avant de regarder les résultats :
  1. critère : protection EN AVAL moyenne sur les budgets 1 %, 3 % et 5 %, origines pondérées, p = 0.35 ;
  2. alpha est choisi sur la graine de réglage (SEED_TUNE) ;
  3. alpha est ensuite FIGÉ et évalué sur SEED_EVAL, jamais utilisée pour le choix.

PYTHONPATH=src python -m blastradius.simulation.tune_risk [dossier_parquet] [sortie.json]
"""
import json
import sys
from pathlib import Path

import numpy as np

from blastradius.graph.loader import load_ecosystem
from blastradius.simulation.cascade import simulate
from blastradius.strategies.selectors import _pct, compute_features, select

ALPHAS = tuple(round(a, 2) for a in np.linspace(0, 1, 11))
BUDGETS = (0.01, 0.03, 0.05)
P, RUNS, BASE_ATTACK = 0.35, 500, 0.1
SEED_TUNE, SEED_EVAL = 7, 42


def _origins(eco, seed):
    w = BASE_ATTACK + eco.vuln.astype(float)
    return np.random.default_rng(seed).choice(eco.n, size=RUNS, p=w / w.sum())


def _downstream(eco, audited, origins, seed):
    """Compromis EN AVAL de chaque origine (origine exclue ; 0 si l'origine est auditée)."""
    tot = np.array([simulate(eco.adj, audited, o, P, np.random.default_rng(seed + 1000 + i))[0]
                    for i, o in enumerate(origins)], dtype=float)
    return np.where(tot > 0, tot - 1, 0.0)


def _protection(inf, base, seed):
    prot = 1 - inf.mean() / max(base.mean(), 1e-9)
    boot = np.random.default_rng(seed + 1).integers(0, len(inf), (2000, len(inf)))
    pb = 1 - inf[boot].mean(1) / np.maximum(base[boot].mean(1), 1e-9)
    return float(prot), [float(np.percentile(pb, 2.5)), float(np.percentile(pb, 97.5))]


def _chosen(eco, feats, strategy, k, seed, i):
    if strategy == "aleatoire":
        return select(strategy, k, feats, eco.n, np.random.default_rng(seed + 5000 + i))
    return select(strategy, k, feats, eco.n, None)


def _single(eco, aud, o, seed, i):
    tot = simulate(eco.adj, aud, o, P, np.random.default_rng(seed + 1000 + i))[0]
    return tot - 1 if tot > 0 else 0.0


def evaluate(eco, feats, strategy, seed):
    """Protection en aval (moyenne, IC95 %) pour chaque budget."""
    origins = _origins(eco, seed)
    none = np.zeros(eco.n, dtype=bool)
    base = _downstream(eco, none, origins, seed)
    out = {}
    for b in BUDGETS:
        k = max(1, round(b * eco.n))
        inf = []
        for i, o in enumerate(origins):
            aud = np.zeros(eco.n, dtype=bool)
            aud[_chosen(eco, feats, strategy, k, seed, i)] = True
            inf.append(_single(eco, aud, o, seed, i))
        out[b] = _protection(np.array(inf), base, seed)
    return out


def main(data="data/processed_v2", out="results/risk_tuning.json"):
    eco, _ = load_ecosystem(data)
    feats = compute_features(eco)
    pct = _pct(feats["centralite"])
    vuln = eco.vuln.astype(float)

    tuning = {}
    for a in ALPHAS:
        f = dict(feats)
        f["risque"] = a * pct + (1 - a) * vuln
        res = evaluate(eco, f, "risque", SEED_TUNE)
        tuning[a] = float(np.mean([res[b][0] for b in BUDGETS]))
    best = max(tuning, key=tuning.get)

    print(f"Réglage (graine {SEED_TUNE}) : protection en aval moyenne selon alpha")
    for a in ALPHAS:
        print(f"  alpha={a:<4} {tuning[a]:6.1%}" + ("   <- retenu" if a == best else ""))

    feats["risque"] = best * pct + (1 - best) * vuln
    print(f"\nÉvaluation sur la graine {SEED_EVAL} (alpha figé = {best}), protection en aval, IC95 % :")
    report = {}
    for s in ("risque", "centralite", "popularite", "aleatoire"):
        res = evaluate(eco, feats, s, SEED_EVAL)
        report[s] = {str(b): {"mean": round(res[b][0], 4), "ci95": [round(x, 4) for x in res[b][1]]} for b in BUDGETS}
        print(f"  {s:<11}" + "".join(f"  {b:.0%}: {res[b][0]:5.1%} [{res[b][1][0]:5.1%}; {res[b][1][1]:5.1%}]" for b in BUDGETS))

    payload = {"protocol": "alpha choisi sur seed_tune puis fige ; evalue sur seed_eval", "seed_tune": SEED_TUNE,
               "seed_eval": SEED_EVAL, "runs": RUNS, "p": P, "budgets": list(BUDGETS),
               "alpha_selected": best, "tuning": {str(a): round(v, 4) for a, v in tuning.items()},
               "evaluation": report}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("\nRésultats :", out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
