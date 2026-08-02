import json
from unittest.mock import MagicMock, patch
import pytest

from app.models.verification import AtomicClaim, EvidenceRelationship, VerifyRequest, VerifyResponse
from app.services.groq_service import extract_and_parse_json, verify_claim_with_groq


def test_evidence_relationship_schema_validation():
    """Test EvidenceRelationship Pydantic model validation and relationship_type constraints."""
    rel = EvidenceRelationship(
        source_url="https://doi.org/10.1038/nature12345",
        relationship_type="supports",
        explanation="Landmark paper confirming CRISPR-Cas9 mechanism."
    )
    assert rel.source_url == "https://doi.org/10.1038/nature12345"
    assert rel.relationship_type == "supports"
    assert "Landmark" in rel.explanation

    # Valid relationship types
    for r_type in ["supports", "partially_supports", "contradicts", "irrelevant", "outdated"]:
        r = EvidenceRelationship(source_url="https://example.org", relationship_type=r_type)
        assert r.relationship_type == r_type

    # Invalid relationship type raises ValidationError
    with pytest.raises(Exception):
        EvidenceRelationship(source_url="https://example.org", relationship_type="invalid_relation")


def test_atomic_claim_with_relationships():
    """Test AtomicClaim schema with nested EvidenceRelationship items."""
    claim = AtomicClaim(
        statement="CRISPR enables double-strand DNA breaks.",
        status="supported",
        evidence="Confirmed by Jinek et al. 2012.",
        citations=["https://doi.org/10.1126/science.1225829"],
        evidence_relationships=[
            EvidenceRelationship(
                source_url="https://doi.org/10.1126/science.1225829",
                relationship_type="supports",
                explanation="Direct experimental proof in purified biochemical system."
            )
        ]
    )
    assert claim.statement == "CRISPR enables double-strand DNA breaks."
    assert len(claim.evidence_relationships) == 1
    assert claim.evidence_relationships[0].relationship_type == "supports"


def test_parse_json_with_evidence_relationships():
    """Test extracting and parsing raw JSON containing explicit evidence_relationships."""
    raw_json = """```json
    {
        "verdict": "true",
        "confidence": 0.95,
        "summary": "CRISPR-Cas9 gene editing is verified by primary literature.",
        "citation_integrity_score": 0.90,
        "atomic_claims": [
            {
                "statement": "CRISPR-Cas9 induces targeted double-strand breaks.",
                "status": "supported",
                "evidence": "Proven in landmark paper Jinek et al. 2012.",
                "citations": ["https://doi.org/10.1126/science.1225829"],
                "evidence_relationships": [
                    {
                        "source_url": "https://doi.org/10.1126/science.1225829",
                        "relationship_type": "supports",
                        "explanation": "Demonstrated Cas9 endonuclease activity in vitro."
                    }
                ]
            }
        ],
        "key_sources": ["https://doi.org/10.1126/science.1225829"],
        "contradictions": [],
        "limitations": null
    }
    ```"""
    parsed = extract_and_parse_json(raw_json)
    assert isinstance(parsed, VerifyResponse)
    assert len(parsed.atomic_claims) == 1
    assert len(parsed.atomic_claims[0].evidence_relationships) == 1
    assert parsed.atomic_claims[0].evidence_relationships[0].relationship_type == "supports"


def test_legacy_atomic_claim_fallback_without_relationships():
    """Test backward compatibility when legacy LLM output omits evidence_relationships."""
    legacy_json = """{
        "verdict": "true",
        "confidence": 0.90,
        "summary": "Legacy response format.",
        "citation_integrity_score": 0.80,
        "atomic_claims": [
            {
                "statement": "Water boils at 100C.",
                "status": "supported",
                "evidence": "Standard physical constant.",
                "citations": ["https://physics.org/water"]
            }
        ],
        "key_sources": ["https://physics.org/water"],
        "contradictions": []
    }"""
    parsed = extract_and_parse_json(legacy_json)
    assert isinstance(parsed, VerifyResponse)
    # Default factory yields empty list for evidence_relationships
    assert parsed.atomic_claims[0].evidence_relationships == []


def test_contradiction_relationship_capture():
    """Test that explicit 'contradicts' relationships populate both evidence_relationships and contradictions."""
    raw_json = """{
        "verdict": "false",
        "confidence": 0.90,
        "summary": "Hydroxychloroquine does not prevent COVID-19.",
        "citation_integrity_score": 0.85,
        "atomic_claims": [
            {
                "statement": "Hydroxychloroquine eliminates 100% of viral load.",
                "status": "refuted",
                "evidence": "RECOVERY clinical trial found no reduction in mortality or viral load.",
                "citations": ["https://doi.org/10.1056/NEJMoa2022926"],
                "evidence_relationships": [
                    {
                        "source_url": "https://doi.org/10.1056/NEJMoa2022926",
                        "relationship_type": "contradicts",
                        "explanation": "Randomized controlled trial demonstrated lack of clinical efficacy."
                    }
                ]
            }
        ],
        "key_sources": ["https://doi.org/10.1056/NEJMoa2022926"],
        "contradictions": ["RECOVERY trial (NEJM 2020) refutes claim of 100% viral elimination."]
    }"""
    parsed = extract_and_parse_json(raw_json)
    assert isinstance(parsed, VerifyResponse)
    assert parsed.verdict == "false"
    assert len(parsed.contradictions) == 1
    assert parsed.atomic_claims[0].evidence_relationships[0].relationship_type == "contradicts"
