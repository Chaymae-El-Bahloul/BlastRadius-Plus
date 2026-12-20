import polars as pl

from blastradius.graph.loader import load_ecosystem
from blastradius.graph.metrics import compute_metrics


def test_metriques_petit_graphe(tmp_path):
    # a et c dépendent de b ; d est isolé
    pkgs = ["a", "b", "c", "d"]
    pl.DataFrame({"package_id": pkgs, "ecosystem": "npm", "name": pkgs}).write_parquet(tmp_path / "packages.parquet")
    pl.DataFrame({"source_id": ["a", "c"], "target_id": ["b", "b"], "ecosystem": "npm"}
                 ).write_parquet(tmp_path / "edges.parquet")
    pl.DataFrame({"package_id": [], "advisory_id": []},
                 schema={"package_id": pl.String, "advisory_id": pl.String}
                 ).write_parquet(tmp_path / "vulnerabilities.parquet")
    eco, ids = load_ecosystem(tmp_path)
    m = compute_metrics(eco, ids).to_dict(as_series=False)
    row = {pid: i for i, pid in enumerate(m["package_id"])}
    assert m["dependents_direct"][row["b"]] == 2
    assert m["dependencies_direct"][row["a"]] == 1
    assert m["dependents_direct"][row["d"]] == 0     # l'isolé reste dans la table
    assert m["pagerank"][row["b"]] == max(m["pagerank"])
