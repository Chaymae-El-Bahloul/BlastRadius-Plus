"""Point d'entrée de l'API.

Lancer : uvicorn blastradius.api.main:app --reload --port 8001
Docs   : http://localhost:8001/docs
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import data_source
from .routes import router

app = FastAPI(
    title="BlastRadius+ API",
    description="Graphe de dépendances npm, stratégies d'audit et diffusion de correctifs.",
    version="0.1.0",
)

# Autorise l'interface (Vite, n'importe quel port local) à appeler l'API
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"message": "BlastRadius+ API", "docs": "/docs"}


@app.get("/api/stats")
def api_stats():
    """Totaux réels de l'écosystème ; 404 si results/metrics.parquet est absent."""
    s = data_source.stats()
    if s is None:
        raise HTTPException(status_code=404, detail="results/metrics.parquet introuvable")
    return s


@app.get("/api/top-risk/pagerank")
def api_top_risk_pagerank(limit: int = 50, include_paths: bool = False):
    """Classement réel (results/metrics.parquet) ; sinon liste de démonstration."""
    return data_source.top_risk_real(limit, include_paths) or data_source.top_risk(limit)


app.include_router(router)
app.include_router(router, prefix="/api")  # le frontend appelle /api/* (proxy Vite)


@app.get("/health")
def health():
    return {"status": "ok"}