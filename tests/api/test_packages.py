from fastapi.testclient import TestClient

from blastradius.api.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_get_package():
    r = client.get("/packages/lodash")
    assert r.status_code == 200
    body = r.json()
    assert body["name"] == "lodash"
    assert 0 <= body["risk_score"] <= 1


def test_unknown_package_404():
    assert client.get("/packages/n-existe-pas").status_code == 404


def test_dependents_transitive_superset():
    direct = client.get("/packages/debug/dependents").json()
    trans = client.get("/packages/debug/dependents?transitive=true").json()
    assert set(direct["dependents"]) <= set(trans["dependents"])


def test_top_risk_sorted():
    r = client.get("/top-risk?limit=5")
    assert r.status_code == 200
    scores = [p["risk_score"] for p in r.json()]
    assert len(scores) == 5
    assert scores == sorted(scores, reverse=True)


def test_simulate_reproducible():
    payload = {"strategy": "weighted_risk", "budget": 0.2, "p": 0.4, "seed": 7}
    a = client.post("/simulate", json=payload).json()
    b = client.post("/simulate", json=payload).json()
    assert a == b
    assert 0 <= a["protection"] <= 1


def test_compare_has_four_strategies():
    r = client.get("/strategies/compare?runs=10")
    assert r.status_code == 200
    assert len(r.json()["curves"]) == 4


def test_patch_diffusion():
    r = client.get("/patch-diffusion?package=lodash&q=0.3")
    assert r.status_code == 200
    body = r.json()
    assert body["p90_delay"] >= body["median_delay"]