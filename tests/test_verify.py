import pytest
from pydantic import ValidationError

from app.core.config import settings
from app.models.verification import AtomicClaim, VerifyRequest, VerifyResponse
from app.services.groq_service import verify_claim_with_groq


def test_verify_request_model_valid():
    """Test valid instantiation of VerifyRequest."""
    req = VerifyRequest(
        claim="Water boils at 100 degrees Celsius at sea level.",
        context="Standard atmospheric conditions.",
        sources=["https://example.org/physics"],
    )
    assert req.claim == "Water boils at 100 degrees Celsius at sea level."
    assert req.context == "Standard atmospheric conditions."
    assert req.sources == ["https://example.org/physics"]


def test_verify_request_model_minimal():
    """Test minimal VerifyRequest with optional fields omitted."""
    req = VerifyRequest(claim="Earth orbits the Sun.")
    assert req.claim == "Earth orbits the Sun."
    assert req.context is None
    assert req.sources is None


def test_verify_request_model_invalid_missing_claim():
    """Test that VerifyRequest rejects payloads without a claim."""
    with pytest.raises(ValidationError):
        VerifyRequest()


def test_verify_request_model_invalid_empty_claim():
    """Test that VerifyRequest rejects empty string claims."""
    with pytest.raises(ValidationError):
        VerifyRequest(claim="")


def test_verify_response_model_valid():
    """Test valid instantiation of VerifyResponse."""
    resp = VerifyResponse(
        verdict="true",
        confidence=0.99,
        summary="Claim verified against authoritative physical constants.",
        citation_integrity_score=0.95,
        atomic_claims=[
            AtomicClaim(
                statement="Water boiling point at 1 atm is 100C",
                status="supported",
                evidence="NIST physics tables confirm 100C boiling point.",
                citations=["https://nist.gov"],
            )
        ],
        key_sources=["https://nist.gov"],
        contradictions=[],
        limitations=None,
    )
    assert resp.verdict == "true"
    assert resp.confidence == 0.99
    assert resp.citation_integrity_score == 0.95
    assert len(resp.atomic_claims) == 1


def test_groq_service_real_verification():
    """Test verify_claim_with_groq service directly with real Groq API key."""
    if not settings.GROQ_API_KEY:
        pytest.skip("GROQ_API_KEY is not set in .env")

    request = VerifyRequest(
        claim="The Eiffel Tower is located in Paris, France.",
        context="Geography question",
    )
    result = verify_claim_with_groq(request)
    assert isinstance(result, VerifyResponse)
    assert result.verdict in ["true", "false", "partially_true", "unverifiable"]
    assert 0.0 <= result.confidence <= 1.0
    assert 0.0 <= result.citation_integrity_score <= 1.0
    assert len(result.summary) > 0


def test_post_verify_endpoint_success(client):
    """Test POST /verify with valid payload returns real Groq verification response."""
    if not settings.GROQ_API_KEY:
        pytest.skip("GROQ_API_KEY is not set in .env")

    payload = {
        "claim": "Speed of light in vacuum is approximately 299,792,458 meters per second.",
        "context": "Physics constants",
    }
    response = client.post("/verify", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] in ["true", "false", "partially_true", "unverifiable"]
    assert 0.0 <= data["confidence"] <= 1.0
    assert 0.0 <= data["citation_integrity_score"] <= 1.0
    assert "atomic_claims" in data
    assert "key_sources" in data


def test_post_verify_endpoint_invalid_payload(client):
    """Test POST /verify with missing claim returns HTTP 422 Unprocessable Entity."""
    response = client.post("/verify", json={})
    assert response.status_code == 422
