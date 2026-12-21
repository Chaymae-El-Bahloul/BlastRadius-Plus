"""API de test BlastRadius+ (données synthétiques) — même contrat JSON que le vrai backend.
Lancer :  uvicorn mock_api.main:app --reload --port 8000
Docs interactives : http://localhost:8000/docs
"""
import os
import random
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="BlastRadius+ (mock)", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])

# ---------- Données synthétiques ----------
RISK = {
    "ms": .67, "flatmap-stream": .65, "debug": .60, "event-stream": .51, "lodash": .50, "ua-parser-js": .40,
    "colors": .35, "minimist": .30, "request": .28, "moment": .25, "chalk": .22, "axios": .20,
    "webpack": .18, "express": .15, "mocha": .12, "jest": .10,
}
# (A, B) = A dépend de B
EDGES = [
    ("debug", "ms"), ("mocha", "ms"), ("webpack", "ms"), ("event-stream", "flatmap-stream"), ("express", "debug"),
    ("mocha", "debug"), ("axios", "debug"), ("jest", "event-stream"), ("webpack", "lodash"), ("request", "lodash"),
    ("axios", "ua-parser-js"), ("jest", "ua-parser-js"), ("jest", "colors"), ("mocha", "colors"),
    ("webpack", "minimist"), ("request", "minimist"), ("jest", "chalk"), ("webpack", "moment"),
]
DEPENDENTS = {n: [] for n in RISK}
DEPENDENCIES = {n: [] for n in RISK}
for a, b in EDGES:
    DEPENDENTS[b].append(a)
    DEPENDENCIES[a].append(b)

SEVERITY = lambda r: "critical" if r >= .6 else "high" if r >= .45 else "medium" if r >= .3 else "low"
VULNS = [
    {"id": f"SYN-2026-{i:03d}", "package": p, "severity": SEVERITY(RISK[p]), "score": round(RISK[p] * 10, 1),
     "summary": f"Vulnérabilité synthétique n°{i} sur {p} (données de test)"}
    for i, p in enumerate(sorted(RISK, key=RISK.get, reverse=True)[:5], 1)
]

# ---------- Simulation Monte Carlo ----------
Strategy = Literal["random", "degree", "risk", "weighted"]

def pick(strategy: str, k: int) -> list[str]:
    ids = list(RISK)
    if strategy == "random":
        return random.sample(ids, min(k, len(ids)))
    score = {"degree": lambda n: len(DEPENDENTS[n]), "risk": lambda n: RISK[n],
             "weighted": lambda n: RISK[n] * (1 + len(DEPENDENTS[n]))}[strategy]
    return sorted(ids, key=score, reverse=True)[:k]

def once(patient: str, audited: set[str], waves: int = 8):
    comp, frontier, curve = {patient}, [patient], [1]
    for _ in range(waves):
        nxt = []
        for u in frontier:
            for v in DEPENDENTS[u]:
                if v in comp or v in audited:
                    continue
                if random.random() < min(.95, .3 + RISK[v] * .9):
                    comp.add(v); nxt.append(v)
        frontier = nxt
        curve.append(len(comp))
    return comp, curve

class SimRequest(BaseModel):
    patient: str = "ms"
    strategy: Strategy = "weighted"
    budget: int = Field(3, ge=0, le=16)
    runs: int = Field(400, ge=10, le=5000)

def simulate(req: SimRequest) -> dict:
    if req.patient not in RISK:
        raise HTTPException(404, f"paquet inconnu : {req.patient}")
    fixed = None if req.strategy == "random" else set(pick(req.strategy, req.budget))
    hit = dict.fromkeys(RISK, 0)
    curve = [0.0] * 9
    total = 0
    for _ in range(req.runs):
        comp, c = once(req.patient, fixed if fixed is not None else set(pick("random", req.budget)))
        for n in comp: hit[n] += 1
        total += len(comp)
        curve = [a + b for a, b in zip(curve, c)]
    mean = total / req.runs
    return {"patient": req.patient, "strategy": req.strategy, "budget": req.budget, "runs": req.runs,
            "mean_compromised": round(mean, 3),
            "protection": round(max(0, 100 * (1 - (mean - 1) / (len(RISK) - 1))), 1),
            "audited": sorted(fixed) if fixed else [],
            "probability": {k: round(v / req.runs, 3) for k, v in hit.items()},
            "curve": [round(x / req.runs, 3) for x in curve]}

# ---------- Endpoints ----------
@app.get("/api/health")
def health():
    return {"status": "ok", "source": "synthetic"}

@app.get("/api/graph")
def graph():
    return {"nodes": [{"id": n, "risk": r, "dependents": len(DEPENDENTS[n]), "dependencies": len(DEPENDENCIES[n])}
                      for n, r in RISK.items()],
            "edges": [{"source": a, "target": b} for a, b in EDGES]}

@app.get("/api/packages")
def packages(q: str = "", min_risk: float = 0):
    rows = [{"name": n, "risk": r, "severity": SEVERITY(r), "dependents": DEPENDENTS[n], "dependencies": DEPENDENCIES[n]}
            for n, r in RISK.items() if q.lower() in n and r >= min_risk]
    return sorted(rows, key=lambda x: -x["risk"])

@app.get("/api/vulnerabilities")
def vulnerabilities():
    return VULNS

@app.post("/api/simulate")
def simulate_endpoint(req: SimRequest):
    return simulate(req)

@app.get("/api/compare")
def compare(patient: str = "ms", budget: int = 3, runs: int = 400):
    res = [simulate(SimRequest(patient=patient, strategy=s, budget=budget, runs=runs))
           for s in ("random", "degree", "risk", "weighted")]
    return sorted(res, key=lambda r: r["mean_compromised"])


# ---------- Métriques réelles (results/metrics.parquet) ----------
def _load_metrics():
    """Cherche metrics.parquet : variable METRICS_PATH, sinon ./results/ puis ../results/."""
    import pandas as pd
    for p in (os.getenv("METRICS_PATH"), Path.cwd() / "results" / "metrics.parquet", Path.cwd().parent / "results" / "metrics.parquet"):
        if p and Path(p).exists():
            df = pd.read_parquet(p)
            df["name"] = df["package_id"].str.removeprefix("npm:")
            df["is_path"] = df["name"].str.contains(">")      # identifiants de type chemin (version + sous-dépendances)
            df["score"] = df["pagerank"] / df["pagerank"].max()
            q = df["pagerank"].quantile([.90, .99, .999])
            df["level"] = "low"
            df.loc[df["pagerank"] >= q[.90], "level"] = "medium"
            df.loc[df["pagerank"] >= q[.99], "level"] = "high"
            df.loc[df["pagerank"] >= q[.999], "level"] = "critical"
            return df, str(p)
    return None, None

METRICS, METRICS_FILE = _load_metrics()

@app.get("/api/top-risk")
def top_risk(limit: int = 50, include_paths: bool = False):
    """Classement par pagerank (centralité = rayon d'impact). Pas de score de vulnérabilité ici."""
    if METRICS is None:
        raise HTTPException(404, "metrics.parquet introuvable (mettre results/metrics.parquet ou METRICS_PATH)")
    df = METRICS if include_paths else METRICS[~METRICS["is_path"]]
    top = df.nlargest(min(limit, 500), "pagerank")
    levels = METRICS["level"].value_counts().to_dict()
    return {"source": METRICS_FILE, "total": int(len(METRICS)), "plain_packages": int((~METRICS["is_path"]).sum()),
            "levels": {k: int(levels.get(k, 0)) for k in ("critical", "high", "medium", "low")},
            "rows": [{"name": r.name, "pagerank": float(r.pagerank), "score": float(r.score), "level": r.level,
                      "dependents": int(r.dependents_direct), "dependencies": int(r.dependencies_direct)}
                     for r in top.itertuples()]}
