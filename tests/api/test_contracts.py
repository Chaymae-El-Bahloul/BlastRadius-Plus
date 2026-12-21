"""Tests de contrat : l'API doit renvoyer ce que le frontend attend.

API lancée, puis :  BASE_URL=http://127.0.0.1:8001 pytest tests/api/test_contracts.py -v
"""
import json
import os
import urllib.error
import urllib.request
from urllib.parse import quote

import pytest

BASE = os.getenv("BASE_URL", "http://127.0.0.1:8001")
PATCH_PACKAGE = os.getenv("PATCH_PACKAGE", "npm:lodash")
NUM = (int, float)
STRATEGIES = {"weighted_risk", "centrality", "popularity", "random"}


def get(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=30) as r:  # même délai que le frontend
            return json.load(r)
    except urllib.error.HTTPError as e:
        pytest.fail(f"GET {path} -> HTTP {e.code} : {e.read()[:300]!r}")


def check(obj, fields, nullable=()):
    for name, types in fields.items():
        assert name in obj, f"champ manquant : {name} dans {obj}"
        value = obj[name]
        if value is None:
            assert name in nullable, f"{name} ne doit pas être null : {obj}"
        else:
            assert isinstance(value, types), f"{name} : type {type(value).__name__} dans {obj}"


def unit(value):
    assert value is None or 0 <= value <= 1, f"hors [0, 1] : {value}"


@pytest.fixture(scope="module")
def graph():
    return get("/api/graph")


@pytest.fixture(scope="module")
def top():
    return get("/api/top-risk?limit=5")


def test_graph(graph):
    assert graph["nodes"] and graph["edges"]
    for n in graph["nodes"]:
        check(n, {"id": str, "name": str, "risk_score": NUM, "dependents_transitive": int},
              nullable={"risk_score"})
        unit(n["risk_score"])
    ids = [n["id"] for n in graph["nodes"]]
    assert len(ids) == len(set(ids)), "identifiants de nœuds en double"
    for e in graph["edges"]:
        assert e["source"] in ids and e["target"] in ids, f"arête orpheline : {e}"


def test_top_risk(top, graph):
    nodes = {n["id"]: n for n in graph["nodes"]}
    assert isinstance(top, list) and 0 < len(top) <= 5
    for p in top:
        check(p, {"id": str, "name": str, "risk_score": NUM, "dependents_direct": int,
                  "dependents_transitive": int, "vulnerability": NUM, "security": NUM},
              nullable={"vulnerability", "security"})
        for k in ("risk_score", "vulnerability", "security"):
            unit(p[k])
        assert p["id"] in nodes, f"id absent du graphe : {p['id']}"
        assert p["risk_score"] == pytest.approx(nodes[p["id"]]["risk_score"], abs=1e-4)
        assert p["dependents_transitive"] == nodes[p["id"]]["dependents_transitive"]
        # /api/graph est un sous-graphe : il peut montrer moins de dépendants que le total
        assert p["dependents_direct"] >= sum(e["target"] == p["id"] for e in graph["edges"])
    scores = [p["risk_score"] for p in top]
    assert scores == sorted(scores, reverse=True)


def test_compare():
    d = get("/api/strategies/compare?p=0.3&seed=42&runs=30")
    check(d, {"p": NUM, "seed": int, "runs": int, "curves": list})
    assert {c["strategy"] for c in d["curves"]} == STRATEGIES
    for c in d["curves"]:
        assert c["points"]
        for pt in c["points"]:
            check(pt, {"budget": NUM, "protection": NUM, "ci_low": NUM, "ci_high": NUM})
            assert pt["ci_low"] <= pt["protection"] <= pt["ci_high"]


def test_patch_diffusion():
    d = get(f"/api/patch-diffusion?package={quote(PATCH_PACKAGE, safe='')}&q=0.3&seed=42")
    check(d, {"package": str, "q": NUM, "seed": int, "n_adopters": int,
              "median_delay": NUM, "p90_delay": NUM, "delays": list},
          nullable={"median_delay", "p90_delay"})
    assert len(d["delays"]) == d["n_adopters"]
    assert all(x is None or isinstance(x, NUM) for x in d["delays"])


def test_vulnerabilities():
    d = get("/api/vulnerabilities?limit=5")
    assert isinstance(d, list) and len(d) <= 5
    for v in d:
        assert any(v.get(k) for k in ("pkg", "package", "package_id", "name")), v
        assert any(v.get(k) for k in ("cve", "vuln_id", "id")), v
        assert "severity" in v, v


def test_package_detail(graph, top):
    ids = [p["id"] for p in top] + [graph["nodes"][-1]["id"]]
    for pid in ids:
        p = get(f"/api/packages/{quote(pid, safe='')}")
        assert p["id"] == pid
        check(p, {"name": str, "risk_score": NUM, "vulnerabilities": list},
              nullable={"risk_score"})
        for v in p["vulnerabilities"]:
            check(v, {"vuln_id": str, "severity": (*NUM, str), "fixed_version": str},
                  nullable={"severity", "fixed_version"})


def test_simulate(graph):
    ids = {n["id"] for n in graph["nodes"]}
    body = {"strategy": "weighted_risk", "budget": 0.05, "p": 0.3, "seed": 42, "runs": 30,
            "origin": graph["nodes"][0]["id"]}
    req = urllib.request.Request(BASE + "/api/simulate", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    check(d, {"audited": list, "mean_compromised_without_audit": NUM,
              "mean_compromised_with_audit": NUM, "protection": NUM, "timeline": list})
    seen = set(d["audited"]).union(*d["timeline"])
    # la démo renvoie des noms courts, comme son graphe ; les données réelles des « npm:... »
    assert all(x.startswith("npm:") == next(iter(ids)).startswith("npm:") for x in seen), seen


def test_unknown_package_is_404():
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(BASE + "/api/packages/inconnu-xyz-000", timeout=30)
    assert e.value.code == 404


def test_no_mock_data():
    body = json.dumps([get("/api/vulnerabilities?limit=5"), get("/api/top-risk?limit=5")])
    assert "MOCK" not in body, "l'API renvoie encore des données mockées"
