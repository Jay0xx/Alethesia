import pytest

from app.core.config import settings
from app.models.verification import VerifyRequest, VerifyResponse
from app.services.groq_service import verify_claim_with_groq
from app.services.tavily_service import search_tavily


def test_tavily_retrieval_service():
    """Test Tavily web search service when TAVILY_API_KEY is configured."""
    if not settings.TAVILY_API_KEY:
        pytest.skip("TAVILY_API_KEY is not set in .env")

    results = search_tavily("James Webb Space Telescope launched in December 2021", max_results=3)
    assert isinstance(results, list)
    assert len(results) > 0
    first = results[0]
    assert "title" in first
    assert "url" in first
    assert "content" in first
    assert first["url"].startswith("http")


def test_grounded_verify_flow(client):
    """Test POST /verify retrieving live Tavily web sources and passing them to Groq."""
    if not settings.TAVILY_API_KEY or not settings.GROQ_API_KEY:
        pytest.skip("TAVILY_API_KEY or GROQ_API_KEY is missing in .env")

    payload = {
        "claim": "The Artemis 1 mission successfully orbited the Moon uncrewed in 2022.",
        "context": "Space exploration missions",
    }
    response = client.post("/verify", json=payload)
    assert response.status_code == 200
    data = response.json()

    # Validate output against VerifyResponse schema
    assert data["verdict"] in ["true", "false", "partially_true", "unverifiable"]
    assert 0.0 <= data["confidence"] <= 1.0
    assert 0.0 <= data["citation_integrity_score"] <= 1.0
    assert isinstance(data["key_sources"], list)
    assert len(data["key_sources"]) > 0
    assert any(url.startswith("http") for url in data["key_sources"])
