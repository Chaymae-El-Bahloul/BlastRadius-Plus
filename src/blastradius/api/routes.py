"""Endpoints de l'API. Pour l'instant branchés sur mock_data.py."""

from fastapi import APIRouter, HTTPException, Query

from . import mock_data as data
from .schemas import (
    CompareResponse,
    DependentsResponse,
    Package,
    PackageDetail,
    PatchDiffusionResponse,
    SimulateRequest,
    SimulateResponse,
)

router = APIRouter()


@router.get("/packages/{package_id}", response_model=PackageDetail)
def get_package(package_id: str):
    pkg = data.get_package(package_id)
    if pkg is None:
        raise HTTPException(status_code=404, detail=f"Paquet inconnu : {package_id}")
    return pkg


@router.get("/packages/{package_id}/dependents", response_model=DependentsResponse)
def get_dependents(package_id: str, transitive: bool = False):
    res = data.get_dependents(package_id, transitive)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Paquet inconnu : {package_id}")
    return res


@router.get("/top-risk", response_model=list[Package])
def top_risk(limit: int = Query(10, ge=1, le=100)):
    return data.top_risk(limit)


@router.post("/simulate", response_model=SimulateResponse)
def simulate(req: SimulateRequest):
    return data.simulate(req.strategy, req.budget, req.p, req.seed, req.runs)


@router.get("/strategies/compare", response_model=CompareResponse)
def compare(
    p: float = Query(0.3, ge=0, le=1),
    seed: int = 42,
    runs: int = Query(50, ge=1, le=500),
):
    return data.compare(p, seed, runs)


@router.get("/patch-diffusion", response_model=PatchDiffusionResponse)
def patch_diffusion(
    package: str = "lodash",
    q: float = Query(0.3, gt=0, le=1),
    seed: int = 42,
):
    res = data.patch_diffusion(package, q, seed)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Paquet inconnu : {package}")
    return res