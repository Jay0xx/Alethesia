import pytest

from app.models.verification import VerifyRequest, VerifyResponse
from app.services.groq_service import verify_claim_with_groq
from app.services.openalex_service import reconstruct_abstract, search_openalex
from app.services.tavily_service import search_tavily


def test_reconstruct_abstract():
    """Test abstract reconstruction from OpenAlex inverted index."""
    inverted = {"CRISPR": [0], "cas9": [1], "gene": [2], "editing": [3]}
    abstract = reconstruct_abstract(inverted)
    assert abstract == "CRISPR cas9 gene editing"


def test_reconstruct_abstract_empty():
    """Test abstract reconstruction handles empty or invalid inputs."""
    assert reconstruct_abstract(None) == ""
    assert reconstruct_abstract({}) == ""


def test_openalex_retrieval_service():
    """Test OpenAlex API query for scientific papers."""
    results = search_openalex("CRISPR Cas9 gene editing efficiency", max_results=3)
    assert isinstance(results, list)
    if len(results) > 0:
        first = results[0]
        assert "title" in first
        assert "authors" in first
        assert "year" in first
        assert "abstract" in first
        assert "doi" in first


def test_openalex_empty_query():
    """Test OpenAlex handling empty query string."""
    assert search_openalex("") == []
    assert search_openalex("   ") == []


def test_multi_source_verification_pipeline(client):
    """Test POST /verify retrieving both OpenAlex academic papers and Tavily web sources."""
    payload = {
        "claim": "CRISPR-Cas9 enables precise double-strand DNA cleavage.",
        "context": "Genomics and molecular biology",
    }
    response = client.post("/verify", json=payload)
    assert response.status_code == 200
    data = response.json()

    # Validate against VerifyResponse schema
    assert data["verdict"] in ["true", "false", "partially_true", "unverifiable"]
    assert 0.0 <= data["confidence"] <= 1.0
    assert 0.0 <= data["citation_integrity_score"] <= 1.0
    assert isinstance(data["key_sources"], list)
    assert len(data["key_sources"]) > 0


def test_verification_handles_empty_retrieval_fallback(monkeypatch, client):
    """Test verification flow when Tavily returns no data (e.g. fallback handling)."""
    monkeypatch.setattr("app.services.retrieval_service.search_tavily", lambda query: [])

    payload = {"claim": "DNA structure is a double helix."}
    response = client.post("/verify", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] in ["true", "false", "partially_true", "unverifiable"]


def test_verification_handles_empty_academic_fallback(monkeypatch, client):
    """Test verification flow when OpenAlex returns no data."""
    monkeypatch.setattr("app.services.retrieval_service.search_openalex", lambda query: [])

    payload = {"claim": "Water boils at 100 degrees Celsius."}
    response = client.post("/verify", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] in ["true", "false", "partially_true", "unverifiable"]

