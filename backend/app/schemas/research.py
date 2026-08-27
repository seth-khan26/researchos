from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ResearchCreateRequest(BaseModel):
    question: str = Field(..., min_length=10)
    context: str | None = None
    depth: str = Field("standard", pattern="^(quick|standard|deep)$")
    output_format: str = Field("report", pattern="^(report|executive_summary|technical_comparison|recommendation)$")
    sources: list[str] = Field(default_factory=lambda: ["web"])


class ResearchProjectOut(BaseModel):
    id: str
    title: str
    question: str
    context: str | None
    status: str
    depth: str
    output_format: str
    progress: int
    created_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}


class ResearchTaskOut(BaseModel):
    id: str
    dimension: str
    description: str
    status: str
    order: int

    model_config = {"from_attributes": True}


class AgentRunOut(BaseModel):
    id: str
    agent_type: str
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    input_tokens: int
    output_tokens: int
    error: str | None
    metadata_: dict[str, Any] = Field(alias="metadata_")

    model_config = {"from_attributes": True, "populate_by_name": True}


class SourceOut(BaseModel):
    id: str
    url: str
    title: str
    domain: str
    author: str | None
    source_type: str
    relevance_score: float
    retrieved_at: datetime

    model_config = {"from_attributes": True}


class EvidenceOut(BaseModel):
    id: str
    source_id: str
    claim: str
    excerpt: str
    relevance_score: float
    confidence: float

    model_config = {"from_attributes": True}


class ClaimOut(BaseModel):
    id: str
    claim: str
    verified: bool
    confidence: float
    verdict: str
    contradiction: str | None
    supporting_source_ids: list[str]

    model_config = {"from_attributes": True}


class ReportOut(BaseModel):
    id: str
    content: str
    format: str
    quality_score: float
    source_quality: float
    evidence_coverage: float
    claim_verification: float
    citation_coverage: float
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportCitationOut(BaseModel):
    id: str
    source_id: str
    citation_number: int
    citation_text: str

    model_config = {"from_attributes": True}


class ResearchDetailOut(ResearchProjectOut):
    tasks: list[ResearchTaskOut] = []
    agent_runs: list[AgentRunOut] = []
    sources: list[SourceOut] = []
    evidence: list[EvidenceOut] = []
    claims: list[ClaimOut] = []
    report: ReportOut | None = None

    model_config = {"from_attributes": True}


# Internal agent structured outputs
class ResearchPlan(BaseModel):
    title: str
    dimensions: list[dict[str, str]]  # [{dimension, description}]
    required_evidence: list[str]
    estimated_queries: int


class SearchQueries(BaseModel):
    queries: list[str]
    rationale: str


class ExtractedEvidence(BaseModel):
    claim: str
    excerpt: str
    confidence: float
    relevance_score: float


class PageEvidence(BaseModel):
    items: list[ExtractedEvidence]


class VerifiedClaim(BaseModel):
    claim: str
    verdict: str  # confirmed | qualified | contradicted | unverified
    confidence: float
    contradiction: str | None
    supporting_source_ids: list[str]
