"""Chaque endpoint, avec real_source et les vrais schémas, sur un petit jeu de Parquet."""
import polars as pl
import pytest
from fastapi.testclient import TestClient

from blastradius.api import real_source as rs
from blastradius.api.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    pkgs = ["npm:r", "npm:b", "npm:a", "npm:c", "npm:d"]
    pl.DataFrame({"package_id": pkgs, "ecosystem": "npm", "name": pkgs}).write_parquet(tmp_path / "packages.parquet")
    pl.DataFrame({"source_id": ["npm:b", "npm:a", "npm:c"], "target_id": ["npm:r", "npm:b", "npm:b"],
                  "ecosystem": "npm"}).write_parquet(tmp_path / "edges.parquet")
    pl.DataFrame({"package_id": ["npm:r"], "advisory_id": ["GHSA-1"], "cvss3_score": [None]},
                 schema={"package_id": pl.String, "advisory_id": pl.String, "cvss3_score": pl.Float64}
                 ).write_parquet(tmp_path / "vulnerabilities.parquet")
    monkeypatch.setenv("BLASTRADIUS_DATA", str(tmp_path))
    caches = (rs._state, rs._transitive, rs._compare)
    for c in caches:
        c.cache_clear()
    yield TestClient(app)
    for c in caches:
        c.cache_clear()


@pytest.mark.parametrize("url", [
    "/api/graph",
    "/api/top-risk?limit=5",
    "/api/vulnerabilities?limit=5",
    "/api/strategies/compare?p=0.3&seed=42&runs=30",
    "/api/patch-diffusion?package=npm%3Ar&q=0.3&seed=42",
    "/api/patch-diffusion?package=npm%3Ad&q=0.3&seed=42",  # aucun dépendant
    "/api/packages/npm%3Ar",
    "/api/packages/npm%3Ar/dependents",
])
def test_get(client, url):
    assert client.get(url).status_code == 200


def test_simulate(client):
    body = {"strategy": "weighted_risk", "budget": 0.05, "p": 0.3, "seed": 42, "runs": 30, "origin": "npm:r"}
    assert client.post("/api/simulate", json=body).status_code == 200
