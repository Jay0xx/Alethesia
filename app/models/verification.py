from typing import Literal
from pydantic import BaseModel, Field


class AtomicClaim(BaseModel):
    """Sub-claim derived from the main claim with fine-grained evidence and status."""

    statement: str = Field(..., description="The specific factual sub-assertion being analyzed.")
    status: Literal["supported", "refuted", "unverified"] = Field(
        ..., description="Verification status of the atomic claim."
    )
    evidence: str = Field(..., description="Supporting or refuting evidence extracted for this statement.")
    citations: list[str] = Field(
        default_factory=list, description="URLs or reference citations backing the evidence."
    )


class VerifyRequest(BaseModel):
    """Payload schema for claim verification requests."""

    claim: str = Field(..., min_length=1, description="The main factual statement or claim to verify.")
    context: str | None = Field(
        default=None, description="Optional background context surrounding the claim."
    )
    sources: list[str] | None = Field(
        default=None, description="Optional list of specific source URLs or text documents to check against."
    )


class VerifyResponse(BaseModel):
    """Structured result payload returned by the verification engine."""

    verdict: Literal["true", "false", "partially_true", "unverifiable"] = Field(
        ..., description="Overall truthfulness verdict."
    )
    confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Confidence score of the verdict ranging from 0.0 to 1.0."
    )
    summary: str = Field(..., description="Concise synthesis explaining the verdict.")
    citation_integrity_score: float = Field(
        ..., ge=0.0, le=1.0, description="Score assessing the reliability and relevance of citations."
    )
    atomic_claims: list[AtomicClaim] = Field(
        ..., description="Breakdown of individual atomic sub-claims analyzed."
    )
    key_sources: list[str] = Field(..., description="Primary sources referenced during evaluation.")
    contradictions: list[str] = Field(
        ..., description="Identified conflicting assertions or counter-evidence."
    )
    limitations: str | None = Field(
        default=None, description="Known constraints or information gaps encountered during verification."
    )
