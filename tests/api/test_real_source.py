import numpy as np
import polars as pl
import pytest

from blastradius.api import real_source as rs


@pytest.fixture
def donnees(tmp_path, monkeypatch):
    # a et c dépendent de b ; b dépend de r ; d isolé ; r a un avis
    pkgs = ["npm:r", "npm:b", "npm:a", "npm:c", "npm:d"]
    pl.DataFrame({"package_id": pkgs, "ecosystem": "npm", "name": pkgs}).write_parquet(tmp_path / "packages.parquet")
    pl.DataFrame({"source_id": ["npm:b", "npm:a", "npm:c"], "target_id": ["npm:r", "npm:b", "npm:b"], "ecosystem": "npm"}
                 ).write_parquet(tmp_path / "edges.parquet")
    pl.DataFrame({"package_id": ["npm:r"], "advisory_id": ["GHSA-1"], "cvss3_score": [None]},
                 schema={"package_id": pl.String, "advisory_id": pl.String, "cvss3_score": pl.Float64}
                 ).write_parquet(tmp_path / "vulnerabilities.parquet")
    monkeypatch.setenv("BLASTRADIUS_DATA", str(tmp_path))
    rs._state.cache_clear()
    rs._transitive.cache_clear()
    yield
    rs._state.cache_clear()
    rs._transitive.cache_clear()


def test_paquet_et_dependants(donnees):
    p = rs.get_package("r")
    assert p["name"] == "r" and p["dependents_direct"] == 1 and p["dependents_transitive"] == 3
    assert p["vulnerability"] == 1.0 and p["security"] is None and p["scorecard"] is None
    assert p["vulnerabilities"][0]["severity"] is None          # CVSS absent : jamais 0
    assert rs.get_package("npm:r") is not None and rs.get_package("inconnu") is None
    assert rs.get_dependents("r", transitive=True)["count"] == 3
    assert rs.get_dependents("b")["dependents"] == ["a", "c"] or rs.get_dependents("b")["count"] == 2


def test_dependances_sens(donnees):
    assert rs.get_package("a")["dependencies"] == ["b"]            # a dépend de b


def test_simulation_deterministe_et_valide(donnees):
    a = rs.simulate("centrality", 0.2, 0.5, 1, 20, source="r")
    assert a == rs.simulate("centrality", 0.2, 0.5, 1, 20, source="r")
    assert 0 <= a["ci_low"] <= a["ci_high"] <= 1 or a["protection"] == 0.0


def test_correctif(donnees):
    res = rs.patch_diffusion("r", 1.0, 1)
    assert res["n_adopters"] == 3 and sorted(res["delays"]) == [1, 2, 2]


def test_comparaison_format_et_determinisme(donnees):
    a = rs.compare(0.5, 3, 20)
    assert a == rs.compare(0.5, 3, 20)
    assert [c["strategy"] for c in a["curves"]] == ["weighted_risk", "centrality", "popularity", "random"]
    assert all(len(c["points"]) == 4 for c in a["curves"])
