"""Schémas Pydantic : le contrat JSON entre l'API, la simulation (Samah) et l'interface."""

from typing import Literal

from pydantic import BaseModel, Field

Strategy = Literal["weighted_risk", "centrality", "popularity", "random"]


class Package(BaseModel):
    id: str
    ecosystem: str = "npm"
    name: str
    risk_score: float = Field(ge=0, le=1)
    dependents_direct: int
    dependents_transitive: int
    vulnerability: float = Field(ge=0, le=1)
    security: float | None = Field(ge=0, le=1)


class Vulnerability(BaseModel):
    vuln_id: str
    severity: float | None = None  # score CVSS ; None si indisponible (jamais remplacé par 0)
    severity_label: str | None = None  # CRITICAL, HIGH, MODERATE, LOW
    fixed_version: str | None = None
    disclosed: str | None = None


class VulnerabilityRow(Vulnerability):
    package: str


class PackageDetail(Package):
    dependencies: list[str]  # paquets dont celui-ci dépend (a DEPENDS_ON b)
    latest_version: str | None = "1.0.0"
    scorecard: float | None = 0  # score OpenSSF (0 à 10)
    vulnerabilities: list[Vulnerability] = []


class DependentsResponse(BaseModel):
    package: str
    transitive: bool
    count: int
    dependents: list[str]


class SimulateRequest(BaseModel):
    strategy: Strategy = "weighted_risk"
    budget: float = Field(0.05, gt=0, le=1, description="part des paquets audités")
    p: float = Field(0.3, ge=0, le=1, description="probabilité de propagation")
    seed: int = 42
    runs: int = Field(50, ge=1, le=500)
    origin: str | None = None  # paquet source ; None = tirage pondéré


class SimulateResponse(BaseModel):
    strategy: Strategy
    budget: float
    p: float
    seed: int
    runs: int
    audited: list[str]
    origin_example: str
    mean_compromised_without_audit: float
    mean_compromised_with_audit: float
    protection: float
    ci_low: float
    ci_high: float
    # une exécution, pas à pas, pour l'animation : timeline[t] = paquets compromis au pas t
    timeline: list[list[str]]


class CurvePoint(BaseModel):
    budget: float
    protection: float
    ci_low: float
    ci_high: float


class StrategyCurve(BaseModel):
    strategy: Strategy
    points: list[CurvePoint]


class CompareResponse(BaseModel):
    p: float
    seed: int
    runs: int
    curves: list[StrategyCurve]


class PatchDiffusionResponse(BaseModel):
    package: str
    q: float
    seed: int
    n_adopters: int
    median_delay: float | None
    p90_delay: float | None
    delays: list[int]  # un délai (en pas de temps) par dépendant


class GraphNode(BaseModel):
    id: str
    name: str
    risk_score: float
    dependents_transitive: int


class GraphEdge(BaseModel):
    source: str  # source DEPENDS_ON target
    target: str


class GraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]