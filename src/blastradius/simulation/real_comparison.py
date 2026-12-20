"""Comparaison des 4 stratégies sur le graphe réel.

PYTHONPATH=src python -m blastradius.simulation.real_comparison --runs 20 --p 0.35
"""
import argparse
import json
import subprocess
import time
from pathlib import Path

from blastradius.graph.loader import load_ecosystem
from blastradius.simulation.montecarlo import BUDGETS, compare
from blastradius.strategies.selectors import compute_features

NOTES = {
    "dataset": "npm_echantillon_partiel_20261220",
    "security": "constante 0.5 : pas de donnees Scorecard, composante sans effet sur le classement",
    "popularity": "proxy : dependants directs bruites (pas de telechargements reels)",
    "limits": "echantillon partiel, non connexe : ne permet pas de conclure sur tout npm",
}


def _commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/processed_v2")
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--p", type=float, nargs="+", default=[0.35])
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="results/real_comparison.json")
    a = ap.parse_args()

    t0 = time.time()
    eco, _ = load_ecosystem(a.data)
    print(f"Graphe réel : {eco.n} paquets, {eco.n_edges} dépendances, {int(eco.vuln.sum())} vulnérables")
    feats = compute_features(eco)
    results = []
    for p in a.p:
        t = time.time()
        results += compare(eco, feats, runs=a.runs, p=p, seed=a.seed)
        print(f"p={p} terminé en {time.time() - t:.1f} s")
    payload = {**NOTES, "git_commit": _commit(), "seed": a.seed, "runs": a.runs, "p_values": a.p,
               "n_packages": eco.n, "n_edges": eco.n_edges, "n_vulnerable": int(eco.vuln.sum()),
               "budgets": list(BUDGETS), "results": results}
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nProtection moyenne (runs={a.runs}) :")
    for p in a.p:
        print(f"p={p}")
        for s in ("risque", "centralite", "popularite", "aleatoire"):
            row = [r for r in results if r["strategy"] == s and r["p"] == p]
            print(f"  {s:<11}" + "".join(f"{r['protected_pct']['mean'] * 100:>8.1f} %" for r in row))
    print(f"\nRésultats : {out}  ({time.time() - t0:.1f} s)")


if __name__ == "__main__":
    main()
