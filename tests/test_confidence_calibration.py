from unittest.mock import MagicMock, patch
import pytest

from app.models.verification import AtomicClaim, EvidenceRelationship, VerifyRequest, VerifyResponse
from app.services.confidence_calibrator import calibrate_confidence
from app.services.groq_service import verify_claim_with_groq


def test_unverifiable_verdict_forces_zero_confidence():
    """Confirm that claims with 'unverifiable' verdict are strictly forced to 0.00 confidence."""
    response = VerifyResponse(
        verdict="unverifiable",
        confidence=0.85,  # High raw LLM confidence
        summary="Speculative future assertion.",
        citation_integrity_score=0.20,
        atomic_claims=[],
        key_sources=[],
        contradictions=[],
    )
    calibrated = calibrate_confidence(response, web_sources=[], academic_sources=[])
    assert calibrated == 0.00


def test_contradiction_penalty_on_true_verdict():
    """Confirm that presence of contradictions reduces confidence for true/partially_true claims."""
    response_no_contradiction = VerifyResponse(
        verdict="true",
        confidence=0.85,
        summary="Verified claim.",
        citation_integrity_score=0.80,
        atomic_claims=[],
        key_sources=["https://doi.org/10.1038/s41586-021"],
        contradictions=[],
    )
    conf_no_contradiction = calibrate_confidence(
        response_no_contradiction,
        web_sources=[],
        academic_sources=[{"title": "Paper 1", "doi": "https://doi.org/10.1038/s41586-021"}]
    )

    response_with_contradiction = VerifyResponse(
        verdict="true",
        confidence=0.85,
        summary="Claim has conflicting evidence.",
        citation_integrity_score=0.80,
        atomic_claims=[
            AtomicClaim(
                statement="Sub-claim A",
                status="supported",
                evidence="Evidence A",
                citations=[],
                evidence_relationships=[
                    EvidenceRelationship(
                        source_url="https://doi.org/10.1038/s41586-021",
                        relationship_type="contradicts",
                        explanation="Conflicting study."
                    )
                ]
            )
        ],
        key_sources=["https://doi.org/10.1038/s41586-021"],
        contradictions=["Conflicting paper published in 2022."],
    )
    conf_with_contradiction = calibrate_confidence(
        response_with_contradiction,
        web_sources=[],
        academic_sources=[{"title": "Paper 1", "doi": "https://doi.org/10.1038/s41586-021"}]
    )

    assert conf_no_contradiction > conf_with_contradiction
    assert 0.0 <= conf_with_contradiction <= 1.0


def test_high_citation_integrity_and_multiple_sources_boost_confidence():
    """Confirm that high citation integrity (>= 0.70) and >= 3 key sources boost confidence."""
    response = VerifyResponse(
        verdict="true",
        confidence=0.60,
        summary="Well-supported scientific consensus.",
        citation_integrity_score=0.85,
        atomic_claims=[],
        key_sources=["https://doi.org/1", "https://doi.org/2", "https://doi.org/3"],
        contradictions=[],
    )
    academic_sources = [
        {"title": "P1", "doi": "https://doi.org/1", "year": 2022},
        {"title": "P2", "doi": "https://doi.org/2", "year": 2023},
        {"title": "P3", "doi": "https://doi.org/3", "year": 2024},
    ]

    calibrated = calibrate_confidence(response, web_sources=[], academic_sources=academic_sources)
    assert calibrated > 0.60
    assert 0.0 <= calibrated <= 1.0


def test_false_verdict_refutation_reinforcement():
    """Confirm that false claims with explicit contradicting evidence retain high refutation confidence."""
    response = VerifyResponse(
        verdict="false",
        confidence=0.80,
        summary="Claim is false based on clinical trials.",
        citation_integrity_score=0.80,
        atomic_claims=[
            AtomicClaim(
                statement="Drug eliminates virus 100%",
                status="refuted",
                evidence="RECOVERY trial showed zero effect.",
                citations=["https://doi.org/10.1056/NEJMoa2022926"],
                evidence_relationships=[
                    EvidenceRelationship(
                        source_url="https://doi.org/10.1056/NEJMoa2022926",
                        relationship_type="contradicts",
                        explanation="Clinical trial refutes claim."
                    )
                ]
            )
        ],
        key_sources=["https://doi.org/10.1056/NEJMoa2022926"],
        contradictions=["NEJM trial refutes 100% viral elimination claim."],
    )
    academic_sources = [
        {"title": "NEJM Study", "doi": "https://doi.org/10.1056/NEJMoa2022926", "year": 2020, "type": "journal-article"}
    ]

    calibrated = calibrate_confidence(response, web_sources=[], academic_sources=academic_sources)
    assert calibrated >= 0.70
    assert 0.0 <= calibrated <= 1.0


def test_end_to_end_calibrated_confidence_integration():
    """End-to-end test confirming verify_claim_with_groq returns calibrated confidence in VerifyResponse."""
    request = VerifyRequest(claim="Water boils at 100 degrees Celsius at sea level.")

    mock_llm_response = VerifyResponse(
        verdict="true",
        confidence=0.70,
        summary="Water boiling point verified.",
        citation_integrity_score=0.90,
        atomic_claims=[],
        key_sources=["https://doi.org/10.1000/1", "https://doi.org/10.1000/2", "https://doi.org/10.1000/3"],
        contradictions=[],
    )

    academic_sources = [
        {"title": "Boiling Point Study 1", "doi": "https://doi.org/10.1000/1", "year": 2021},
        {"title": "Boiling Point Study 2", "doi": "https://doi.org/10.1000/2", "year": 2022},
        {"title": "Boiling Point Study 3", "doi": "https://doi.org/10.1000/3", "year": 2023},
    ]

    with patch("app.services.groq_service.retrieve_sources_concurrently", return_value={
        "tavily_sources": [], "openalex_sources": academic_sources, "tavily_duration": 0.1, "openalex_duration": 0.1, "total_duration": 0.1, "tavily_success": True, "openalex_success": True
    }), patch("app.services.groq_service.get_groq_client", return_value=MagicMock()):
        with patch("app.services.groq_service.extract_and_parse_json", return_value=mock_llm_response.model_copy()):
            response = verify_claim_with_groq(request)

    assert isinstance(response, VerifyResponse)
    assert 0.0 <= response.confidence <= 1.0
    assert response.confidence >= 0.70  # Calibrated boost from high citation integrity & 3 DOIs
