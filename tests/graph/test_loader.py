import polars as pl
import pytest

from blastradius.graph.loader import load_ecosystem


def _write(tmp_path, pkgs, edges, vulns):
    pl.DataFrame({"package_id": pkgs, "ecosystem": "npm", "name": pkgs}).write_parquet(tmp_path / "packages.parquet")
    pl.DataFrame({"source_id": [e[0] for e in edges], "target_id": [e[1] for e in edges],
                  "ecosystem": "npm"}, schema={"source_id": pl.String, "target_id": pl.String, "ecosystem": pl.String}
                 ).write_parquet(tmp_path / "edges.parquet")
    pl.DataFrame({"package_id": vulns, "advisory_id": [f"G{i}" for i in range(len(vulns))]},
                 schema={"package_id": pl.String, "advisory_id": pl.String}).write_parquet(tmp_path / "vulnerabilities.parquet")


def test_sens_des_aretes(tmp_path):
    # a et c dépendent de b : b doit avoir a et c comme dépendants
    _write(tmp_path, ["a", "b", "c", "d"], [("a", "b"), ("c", "b")], ["b"])
    eco, ids = load_ecosystem(tmp_path)
    b = ids.index("b")
    assert sorted(ids[i] for i in eco.adj[b]) == ["a", "c"]
    assert eco.adj[ids.index("a")] == []
    assert eco.n == 4 and eco.n_edges == 2          # d isolé est conservé
    assert eco.vuln[b] and not eco.vuln[ids.index("a")]


def test_doublons_et_auto_dependance(tmp_path):
    _write(tmp_path, ["a", "b"], [("a", "b"), ("a", "b"), ("a", "a")], [])
    eco, _ = load_ecosystem(tmp_path)
    assert eco.n_edges == 1


def test_arete_vers_paquet_inconnu(tmp_path):
    _write(tmp_path, ["a"], [("a", "zzz")], [])
    with pytest.raises(ValueError):
        load_ecosystem(tmp_path)


def test_adjacence_deterministe(tmp_path):
    # Même fichier => même liste d'adjacence (sinon les graines ne rendent pas les simulations reproductibles)
    import numpy as np

    rng = np.random.default_rng(0)
    n = 3000
    pkgs = [f"p{i}" for i in range(n)]
    edges = sorted({(pkgs[i], pkgs[int(j)]) for i in range(1, n) for j in rng.integers(0, i, 3)})
    _write(tmp_path, pkgs, edges, [])
    runs = [load_ecosystem(tmp_path)[0].adj for _ in range(4)]
    assert all(r == runs[0] for r in runs[1:])
