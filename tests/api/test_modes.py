"""Aucun repli silencieux sur des données fictives, et résultats de référence fidèles."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from blastradius.api.main import app

client = TestClient(app)


@pytest.fixture
def sans_parquet(monkeypatch):
    monkeypatch.delenv("BLASTRADIUS_DATA", raising=False)
    monkeypatch.delenv("BLASTRADIUS_DEMO", raising=False)


@pytest.mark.parametrize("url", ["/api/top-risk", "/api/strategies/compare",
                                 "/api/packages/lodash", "/api/patch-diffusion?package=lodash"])
def test_pas_de_donnees_fictives(sans_parquet, url):
    assert client.get("/api/status").json() == {"mode": "results"}
    assert client.get(url).status_code == 503


def test_demo_explicite(monkeypatch):
    monkeypatch.delenv("BLASTRADIUS_DATA", raising=False)
    monkeypatch.setenv("BLASTRADIUS_DEMO", "1")
    assert client.get("/api/status").json() == {"mode": "demo"}
    assert client.get("/api/top-risk").status_code == 200


def test_reference(sans_parquet):
    r = client.get("/api/reference").json()
    assert (r["nodes"], r["edges"], r["strategies"], r["runs"], r["seed"]) == (68262, 151597, 4, 500, 42)
    assert r["downstream"]["popularity"]["0.05"] == pytest.approx(0.872)
    assert r["total"]["weighted_risk"]["0.05"]["mean"] == pytest.approx(0.4398)
    # la copie utilisée par le mode démo de l'interface doit rester identique
    copie = Path(__file__).resolve().parents[2] / "frontend/public/data/reference.json"
    assert json.loads(copie.read_text(encoding="utf-8")) == r
