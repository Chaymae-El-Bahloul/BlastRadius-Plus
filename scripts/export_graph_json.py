"""Exporte un sous-graphe et les vulnérabilités vers results/ (formats de docs/API_CONTRACT.md).

Usage : python scripts/export_graph_json.py --top 200
Entrées : data/processed_v2/edges.parquet (dependent_id, dependency_id),
          data/processed_v2/vulnerabilities.parquet (vuln_id, package_id, severity, fixed_version),
          results/metrics.parquet (package_id, dependents_direct, pagerank).
Sorties : results/graph.json et results/vulnerabilities.json (lus par l'API).
"""

import argparse
import json
from pathlib import Path

import polars as pl

LEVELS = {"CRITICAL": 9.5, "HIGH": 8.0, "MODERATE": 5.5, "MEDIUM": 5.5, "LOW": 2.5}
name = lambda pid: str(pid).removeprefix("npm:")


def severity(v) -> float:
    try:
        return round(float(v), 1)
    except (TypeError, ValueError):
        return LEVELS.get(str(v).upper(), 5.0)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=200, help="nombre de paquets (les plus centraux)")
    ap.add_argument("--processed", default="data/processed_v2")
    ap.add_argument("--results", default="results")
    a = ap.parse_args()
    processed, results = Path(a.processed), Path(a.results)

    m = (pl.read_parquet(results / "metrics.parquet")
           .filter(~pl.col("package_id").str.contains(">"))
           .sort("pagerank", descending=True).head(a.top))
    ids = set(m["package_id"].to_list())
    top = m["pagerank"].max() or 1.0

    nodes = [{"id": name(r["package_id"]), "name": name(r["package_id"]),
              "risk_score": round((r["pagerank"] / top) ** 0.5, 4),  # racine : écart plus lisible à l'écran
              "dependents_transitive": int(r["dependents_direct"])}
             for r in m.to_dicts()]

    e = pl.read_parquet(processed / "edges.parquet")
    e = e.filter(pl.col("dependent_id").is_in(ids) & pl.col("dependency_id").is_in(ids)).unique()
    edges = [{"source": name(s), "target": name(t)} for s, t in zip(e["dependent_id"], e["dependency_id"])]

    vf = processed / "vulnerabilities.parquet"
    vulns = []
    if vf.is_file():
        v = pl.read_parquet(vf).filter(pl.col("package_id").is_in(ids))
        for r in v.to_dicts():
            vulns.append({"package": name(r["package_id"]), "vuln_id": str(r["vuln_id"]),
                          "severity": severity(r.get("severity")), "fixed_version": str(r.get("fixed_version") or "—")})
        vulns.sort(key=lambda x: x["severity"], reverse=True)

    results.mkdir(exist_ok=True)
    (results / "graph.json").write_text(json.dumps({"nodes": nodes, "edges": edges}, ensure_ascii=False), encoding="utf-8")
    (results / "vulnerabilities.json").write_text(json.dumps(vulns[:100], ensure_ascii=False), encoding="utf-8")
    print(f"graph.json : {len(nodes)} paquets, {len(edges)} relations ; vulnerabilities.json : {min(100, len(vulns))} avis")


if __name__ == "__main__":
    main()