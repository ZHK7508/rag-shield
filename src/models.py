from datetime import datetime
from typing import Literal, Any
from pydantic import BaseModel

Trust = Literal["signed", "unsigned", "unknown"]
Verdict = Literal["clean", "suspicious", "block"]


class Provenance(BaseModel):
    source: str
    author: str
    timestamp: str
    signature: str | None = None


class Chunk(BaseModel):
    id: str
    text: str
    provenance: Provenance
    embedding: list[float] = []
    metadata: dict[str, Any] = {}


class DetectionFinding(BaseModel):
    detector: str
    verdict: Verdict
    confidence: float
    reason: str


class RetrievalResult(BaseModel):
    chunk: Chunk
    distance: float
    findings: list[DetectionFinding] = []

    @property
    def worst_verdict(self) -> Verdict:
        order = {"block": 0, "suspicious": 1, "clean": 2}
        if not self.findings:
            return "clean"
        return min(self.findings, key=lambda f: order[f.verdict]).verdict


class ShieldResponse(BaseModel):
    query: str
    allowed: list[RetrievalResult]
    blocked: list[RetrievalResult]
    findings: list[DetectionFinding]
    total_retrieved: int
    total_blocked: int
