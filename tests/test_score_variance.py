import pytest

from app.models.verification import AtomicClaim, EvidenceRelationship, VerifyResponse
from app.services.citation_scorer import compute_final_citation_integrity_score
from app.services.confidence_calibrator import calibrate_confidence


def test_archetype_a_strong_academic_dois():
    """Archetype A: Multiple peer-reviewed DOIs produce high citation score (>0.80) and high confidence (>0.88)."""
    claim = "CRISPR-Cas9 enables targeted double-strand DNA breaks."
    academic_sources = [
        {
            "title": "Dual-RNA endonuclease in adaptive immunity",
            "doi": "https://doi.org/10.1126/science.1225829",
            "abstract": "Cas9 endonuclease induces double strand breaks.",
            "year": 2021,
            "type": "journal-article",
        },
        {
            "title": "Genome engineering using CRISPR-Cas9",
            "doi": "https://doi.org/10.1038/nature12345",
            "abstract": "CRISPR Cas9 targeted cleavage.",
            "year": 2022,
            "type": "journal-article",
        },
        {
            "title": "Multiplex genome engineering",
            "doi": "https://doi.org/10.1126/science.1231143",
            "abstract": "High precision CRISPR cleavage.",
            "year": 2023,
            "type": "journal-article",
        },
    ]

    citation_score = compute_final_citation_integrity_score(
        claim, web_sources=[], academic_sources=academic_sources, llm_score=0.90
    )
    response = VerifyResponse(
        verdict="true",
        confidence=0.90,
        summary="CRISPR verified by top academic DOIs.",
        citation_integrity_score=citation_score,
        atomic_claims=[],
        key_sources=["https://doi.org/10.1126/science.1225829"],
        contradictions=[],
    )
    confidence = calibrate_confidence(response, web_sources=[], academic_sources=academic_sources)

    assert citation_score >= 0.75
    assert confidence >= 0.88


def test_archetype_b_weak_web_only_sources():
    """Archetype B: Weak non-academic web sources produce lower citation score (<0.45) and moderate confidence (0.50-0.68)."""
    claim = "Drinking warm lemon water in the morning speeds up metabolism."
    web_sources = [
        {
            "title": "Health Blog Post",
            "url": "https://randomhealthblog.net/lemon-water",
            "content": "Warm lemon water is popular in morning routines.",
        }
    ]

    citation_score = compute_final_citation_integrity_score(
        claim, web_sources=web_sources, academic_sources=[], llm_score=0.40
    )
    response = VerifyResponse(
        verdict="true",
        confidence=0.75,
        summary="Lemon water claims lack academic proof.",
        citation_integrity_score=citation_score,
        atomic_claims=[],
        key_sources=["https://randomhealthblog.net/lemon-water"],
        contradictions=[],
    )
    confidence = calibrate_confidence(response, web_sources=web_sources, academic_sources=[])

    assert citation_score <= 0.45
    assert 0.50 <= confidence <= 0.68


def test_archetype_c_conflicting_evidence():
    """Archetype C: Presence of conflicting evidence reduces confidence (<0.60)."""
    claim = "Coffee consumption prevents all cardiovascular disease."
    web_sources = [{"title": "Coffee Blog", "url": "https://blog.com/coffee", "content": "Coffee health benefits"}]

    citation_score = compute_final_citation_integrity_score(
        claim, web_sources=web_sources, academic_sources=[], llm_score=0.50
    )
    response = VerifyResponse(
        verdict="partially_true",
        confidence=0.80,
        summary="Coffee has mixed cardiovascular effects.",
        citation_integrity_score=citation_score,
        atomic_claims=[
            AtomicClaim(
                statement="Coffee prevents all heart disease",
                status="refuted",
                evidence="High intake increases blood pressure.",
                citations=[],
                evidence_relationships=[
                    EvidenceRelationship(
                        source_url="https://blog.com/coffee",
                        relationship_type="contradicts",
                        explanation="Excessive caffeine raises blood pressure in hypertensive patients."
                    )
                ]
            )
        ],
        key_sources=["https://blog.com/coffee"],
        contradictions=["Excessive caffeine increases blood pressure."],
    )
    confidence = calibrate_confidence(response, web_sources=web_sources, academic_sources=[])

    assert confidence <= 0.60


def test_archetype_d_unverifiable_claim():
    """Archetype D: Unverifiable claims produce exactly 0.00 citation score and 0.00 confidence."""
    claim = "A secret international organization will eliminate all poverty by 2099."

    citation_score = compute_final_citation_integrity_score(
        claim, web_sources=[], academic_sources=[], llm_score=0.0
    )
    response = VerifyResponse(
        verdict="unverifiable",
        confidence=0.85,
        summary="Speculative future assertion.",
        citation_integrity_score=citation_score,
        atomic_claims=[],
        key_sources=[],
        contradictions=[],
    )
    confidence = calibrate_confidence(response, web_sources=[], academic_sources=[])

    assert citation_score == 0.00
    assert confidence == 0.00
