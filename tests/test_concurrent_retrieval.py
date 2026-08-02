import asyncio
import time
from unittest.mock import patch, MagicMock
import pytest

from app.models.verification import VerifyRequest, VerifyResponse
from app.services.retrieval_service import retrieve_sources_concurrently
from app.services.groq_service import async_verify_claim_with_groq, verify_claim_with_groq


@pytest.mark.anyio
async def test_concurrent_execution_timing_and_parallelism():
    """Confirm both Tavily and OpenAlex retrievals run concurrently using asyncio.gather."""
    def mock_tavily(query, max_results=5):
        time.sleep(0.3)
        return [{"title": "Web Result", "url": "https://example.com", "content": "Tavily content"}]

    def mock_openalex(query, max_results=5):
        time.sleep(0.3)
        return [{"title": "Academic Paper", "doi": "https://doi.org/10.1000/182", "abstract": "OpenAlex content", "authors": ["Author A"], "year": 2024, "type": "article"}]

    with patch("app.services.retrieval_service.search_tavily", side_effect=mock_tavily) as mock_t, \
         patch("app.services.retrieval_service.search_openalex", side_effect=mock_openalex) as mock_o:

        start = time.perf_counter()
        result = await retrieve_sources_concurrently("Quantum computing")
        elapsed = time.perf_counter() - start

        # Both mocks slept 0.3s. Sequential would take >= 0.6s.
        # Concurrent execution should finish in ~0.3s (< 0.5s).
        assert mock_t.called
        assert mock_o.called
        assert len(result["tavily_sources"]) == 1
        assert len(result["openalex_sources"]) == 1
        assert result["tavily_success"] is True
        assert result["openalex_success"] is True
        assert elapsed < 0.55, f"Expected concurrent execution < 0.55s, took {elapsed:.3f}s"
        assert result["total_duration"] < (result["tavily_duration"] + result["openalex_duration"])


@pytest.mark.anyio
async def test_tavily_fails_openalex_succeeds():
    """Test partial failure case where Tavily raises an Exception but OpenAlex succeeds."""
    def mock_tavily_fail(query, max_results=5):
        raise RuntimeError("Tavily API rate limit 429")

    def mock_openalex_success(query, max_results=5):
        return [{"title": "Nature Paper", "doi": "https://doi.org/10.1038/s41586", "abstract": "CRISPR breakthrough", "authors": ["Dr. Smith"], "year": 2023, "type": "article"}]

    with patch("app.services.retrieval_service.search_tavily", side_effect=mock_tavily_fail), \
         patch("app.services.retrieval_service.search_openalex", side_effect=mock_openalex_success):

        result = await retrieve_sources_concurrently("CRISPR gene editing")

        assert result["tavily_success"] is False
        assert result["tavily_sources"] == []
        assert result["openalex_success"] is True
        assert len(result["openalex_sources"]) == 1
        assert result["openalex_sources"][0]["title"] == "Nature Paper"


@pytest.mark.anyio
async def test_openalex_fails_tavily_succeeds():
    """Test partial failure case where OpenAlex raises an Exception but Tavily succeeds."""
    def mock_tavily_success(query, max_results=5):
        return [{"title": "BBC News", "url": "https://bbc.com/news/123", "content": "Web search details"}]

    def mock_openalex_fail(query, max_results=5):
        raise ConnectionError("OpenAlex service timeout")

    with patch("app.services.retrieval_service.search_tavily", side_effect=mock_tavily_success), \
         patch("app.services.retrieval_service.search_openalex", side_effect=mock_openalex_fail):

        result = await retrieve_sources_concurrently("Global economic trends")

        assert result["tavily_success"] is True
        assert len(result["tavily_sources"]) == 1
        assert result["openalex_success"] is False
        assert result["openalex_sources"] == []


@pytest.mark.anyio
async def test_both_services_succeed():
    """Test standard case where both Tavily and OpenAlex succeed concurrently."""
    tavily_mock_data = [{"title": "Web Source 1", "url": "https://web.org", "content": "Sample web content"}]
    openalex_mock_data = [{"title": "Paper 1", "doi": "https://doi.org/10.1000/1", "abstract": "Sample abstract", "authors": ["Jane Doe"], "year": 2022, "type": "article"}]

    with patch("app.services.retrieval_service.search_tavily", return_value=tavily_mock_data), \
         patch("app.services.retrieval_service.search_openalex", return_value=openalex_mock_data):

        result = await retrieve_sources_concurrently("Water boils at 100 degrees Celsius")

        assert result["tavily_success"] is True
        assert result["openalex_success"] is True
        assert result["tavily_sources"] == tavily_mock_data
        assert result["openalex_sources"] == openalex_mock_data


def test_verify_response_schema_validity_after_concurrent_retrieval():
    """Confirm the final VerifyResponse schema remains 100% valid after concurrent retrieval."""
    request = VerifyRequest(claim="Water boils at 100 degrees Celsius at sea level.")
    
    mock_tavily = [{"title": "Physics Lab", "url": "https://physics.edu/water", "content": "Boiling point info"}]
    mock_openalex = [{"title": "Thermodynamics Journal", "doi": "https://doi.org/10.1000/thermo", "abstract": "Water boiling point study", "authors": ["A. Kelvin"], "year": 2021, "type": "article"}]

    with patch("app.services.retrieval_service.search_tavily", return_value=mock_tavily), \
         patch("app.services.retrieval_service.search_openalex", return_value=mock_openalex):

        response = verify_claim_with_groq(request)

        assert isinstance(response, VerifyResponse)
        assert response.verdict in ["true", "false", "partially_true", "unverifiable"]
        assert 0.0 <= response.confidence <= 1.0
        assert 0.0 <= response.citation_integrity_score <= 1.0
        assert isinstance(response.key_sources, list)
        assert len(response.key_sources) > 0
