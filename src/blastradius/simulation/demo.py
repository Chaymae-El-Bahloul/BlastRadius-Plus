"""Démo sur graphe synthétique :  PYTHONPATH=src python -m blastradius.simulation.demo"""
import json
import time
from pathlib import Path

from blastradius.simulation.montecarlo import BUDGETS, compare
from blastradius.simulation.synthetic import make_ecosystem
from blastradius.strategies.selectors import STRATEGIES, compute_features


def main(n=5000, runs=200, p=0.35):
    t0 = time.time()
    eco = make_ecosystem(n=n)
    print(f"Graphe synthétique : {eco.n} paquets, {eco.n_edges} dépendances, {eco.vuln.sum()} vulnérables")
    res = compare(eco, compute_features(eco), runs=runs, p=p)
    print(f"\nProtection moyenne (runs={runs}, p={p}) :")
    print(f"{'stratégie':<12}" + "".join(f"{b*100:>9.1f} %" for b in BUDGETS))
    for s in STRATEGIES:
        row = [r for r in res if r["strategy"] == s]
        print(f"{s:<12}" + "".join(f"{r['protected_pct']['mean']*100:>9.1f}  " for r in row))
    out = Path(__file__).resolve().parents[3] / "results" / "synthetic_comparison.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"\nRésultats : {out}  ({time.time()-t0:.1f} s)")


if __name__ == "__main__":
    main()
