"""Point d'entrée de l'API.

Lancer : uvicorn blastradius.api.main:app --reload
Docs   : http://localhost:8000/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routes import router

app = FastAPI(
    title="BlastRadius+ API",
    description="Graphe de dépendances npm, stratégies d'audit et diffusion de correctifs.",
    version="0.1.0",
)

# Autorise l'interface (Vite : 5173) à appeler l'API (8000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok"}