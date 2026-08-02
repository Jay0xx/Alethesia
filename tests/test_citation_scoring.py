from unittest.mock import MagicMock, patch
import pytest

from app.models.verification import VerifyRequest, VerifyResponse
from app.services.citation_scorer import (
    calculate_deterministic_citation_score,
    calculate_relevance_score,
    compute_final_citation_integrity_score,
    is_authoritative_domain,
)
from app.services.groq_service import verify_claim_with_groq


def test_authoritative_domain_extraction():
    """Test domain authority recognition for academic and government URLs."""
    assert is_authoritative_domain("https://doi.org/10.1038/s41586") is True
    assert is_authoritative_domain("https://www.ncbi.nlm.nih.gov/pmc/articles/PMC123456") is True
    assert is_authoritative_domain("https://cdc.gov/flu/index.html") is True
    assert is_authoritative_domain("https://harvard.edu/research") is True
    assert is_authoritative_domain("https://nature.com/articles/s41586") is True
    assert is_authoritative_domain("https://randomblog.com/post/123") is False


def test_keyword_relevance_calculation():
    """Test claim keyword overlap ratio calculation."""
    claim = "Water boils at 100 degrees Celsius at sea level"
    corpus = "Study confirms that pure water boils at 100 degrees Celsius under standard sea level pressure."
    relevance = calculate_relevance_score(claim, corpus)
    assert relevance > 0.70

    irrelevant_corpus = "Sports scores and movie reviews for the weekend."
    assert calculate_relevance_score(claim, irrelevant_corpus) == 0.0


def test_deterministic_scoring_empty_sources():
    """Test that empty source list produces 0.0 deterministic score."""
    score = calculate_deterministic_citation_score("Water boils at 100C", [], [])
    assert score == 0.0

    blended = compute_final_citation_integrity_score("Water boils at 100C", [], [], llm_score=0.95)
    assert blended == 0.0


def test_deterministic_scoring_weak_web_sources():
    """Test score for weak, non-authoritative web sources."""
    web_sources = [
        {"title": "Blog post", "url": "https://genericblog.net/post", "content": "Some unverified text."}
    ]
    score = calculate_deterministic_citation_score("Water boils at 100C", web_sources, [])
    assert 0.0 <= score <= 0.20


def test_deterministic_scoring_high_authority_academic_sources():
    """Test score when high-authority peer-reviewed DOIs and recent papers are present."""
    academic_sources = [
        {
            "title": "Thermodynamics of Water Boiling Point at Sea Level",
            "doi": "https://doi.org/10.1038/s41586-021-001",
            "abstract": "Water boils at 100 degrees Celsius under standard atmospheric pressure.",
            "authors": ["A. Kelvin"],
            "year": 2021,
            "type": "journal-article",
        },
        {
            "title": "Physical Chemistry Constants and Boiling Dynamics",
            "doi": "https://doi.org/10.1016/j.physchem.2022.05.001",
            "abstract": "Experimental measurement of water boiling at sea level.",
            "authors": ["B. Fahrenheit"],
            "year": 2022,
            "type": "journal-article",
        },
    ]

    score = calculate_deterministic_citation_score("Water boils at 100 degrees Celsius", [], academic_sources)
    assert score >= 0.65


def test_score_blending_70_30_weighted():
    """Test that deterministic score (70%) and LLM score (30%) blend and clamp to [0.0, 1.0]."""
    academic_sources = [
        {
            "title": "CRISPR-Cas9 Gene Editing",
            "doi": "https://doi.org/10.1038/nature12345",
            "abstract": "CRISPR-Cas9 enables targeted double-strand DNA breaks.",
            "authors": ["Jinek et al."],
            "year": 2021,
            "type": "journal-article",
        },
        {
            "title": "Genome Engineering",
            "doi": "https://doi.org/10.1126/science.1231143",
            "abstract": "Targeted DNA breaks in eukaryotic cells.",
            "authors": ["Cong et al."],
            "year": 2022,
            "type": "journal-article",
        },
    ]
    blended = compute_final_citation_integrity_score(
        claim="CRISPR-Cas9 enables targeted double-strand DNA breaks",
        web_sources=[],
        academic_sources=academic_sources,
        llm_score=0.70,
        deterministic_weight=0.70,
    )
    assert 0.0 <= blended <= 1.0
    assert blended > 0.60  # Lifted by multiple Tier 1 academic DOIs


def test_end_to_end_citation_score_reflects_source_quality():
    """End-to-end test confirming final citation_integrity_score is higher for academic DOIs vs weak web sources."""
    claim = "CRISPR-Cas9 enables targeted double-strand DNA breaks."
    request = VerifyRequest(claim=claim)

    weak_web = [{"title": "Forum Post", "url": "https://randomforum.org/thread/1", "content": "CRISPR DNA stuff"}]
    strong_academic = [
        {
            "title": "A Programmable Dual-RNA-Guided DNA Endonuclease in Adaptive Bacterial Immunity",
            "doi": "https://doi.org/10.1126/science.1225829",
            "abstract": "CRISPR-Cas9 enables targeted double-strand DNA breaks in eukaryotic genomes.",
            "authors": ["Jinek M", "Doudna JA"],
            "year": 2021,
            "type": "journal-article",
        }
    ]

    mock_llm_response = VerifyResponse(
        verdict="true",
        confidence=0.95,
        summary="CRISPR verified.",
        citation_integrity_score=0.60,
        atomic_claims=[],
        key_sources=[],
        contradictions=[],
    )

    with patch("app.services.groq_service.retrieve_sources_concurrently", return_value={
        "tavily_sources": weak_web, "openalex_sources": [], "tavily_duration": 0.1, "openalex_duration": 0.1, "total_duration": 0.1, "tavily_success": True, "openalex_success": True
    }), patch("app.services.groq_service.get_groq_client", return_value=MagicMock()):
        with patch("app.services.groq_service.extract_and_parse_json", return_value=mock_llm_response.model_copy()):
            resp_weak = verify_claim_with_groq(request)

    with patch("app.services.groq_service.retrieve_sources_concurrently", return_value={
        "tavily_sources": [], "openalex_sources": strong_academic, "tavily_duration": 0.1, "openalex_duration": 0.1, "total_duration": 0.1, "tavily_success": True, "openalex_success": True
    }), patch("app.services.groq_service.get_groq_client", return_value=MagicMock()):
        with patch("app.services.groq_service.extract_and_parse_json", return_value=mock_llm_response.model_copy()):
            resp_strong = verify_claim_with_groq(request)

    assert isinstance(resp_weak, VerifyResponse)
    assert isinstance(resp_strong, VerifyResponse)
    assert resp_strong.citation_integrity_score > resp_weak.citation_integrity_score
    assert 0.0 <= resp_weak.citation_integrity_score <= 1.0
    assert 0.0 <= resp_strong.citation_integrity_score <= 1.0
