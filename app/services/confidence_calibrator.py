import logging
from typing import Any, Sequence

from app.models.verification import VerifyResponse

logger = logging.getLogger("alethesia.confidence_calibrator")


def calibrate_confidence(
    response: VerifyResponse,
    web_sources: Sequence[dict[str, Any]] | None = None,
    academic_sources: Sequence[dict[str, Any]] | None = None,
) -> float:
    """Evidence-Grounded Confidence Calibration Engine.

    Dynamic Confidence Spectrum:
      - Strong Multi-Source Academic DOIs (True + High Citation Score >= 0.75) : 0.90 - 0.98
      - Moderate / Web-Only Support (True + Low Citation Score < 0.45)        : 0.50 - 0.68
      - Refuted False Claim with Strong Evidence                              : 0.85 - 0.95
      - Conflicting Evidence / Partial Truth                                  : 0.45 - 0.65
      - Unverifiable Claims                                                   : 0.00
    """
    raw_confidence = float(response.confidence if response.confidence is not None else 0.0)
    verdict = response.verdict
    citation_score = float(response.citation_integrity_score if response.citation_integrity_score is not None else 0.0)
    contradictions = response.contradictions or []
    key_sources = response.key_sources or []

    web_sources = web_sources or []
    academic_sources = academic_sources or []
    total_retrieved_sources = len(web_sources) + len(academic_sources)
    academic_count = len(academic_sources)

    # Rule 1: Unverifiable claims MUST be forced to 0.00
    if verdict == "unverifiable":
        logger.info(
            f"[Confidence Calibrator] Verdict is 'unverifiable'. "
            f"Raw LLM Confidence: {raw_confidence:.2f} -> Calibrated Confidence: 0.00"
        )
        return 0.0

    # Rule 2: Zero Sources Penalty
    if total_retrieved_sources == 0 and len(key_sources) == 0:
        logger.info("[Confidence Calibrator] Zero sources retrieved. Forcing confidence to 0.00")
        return 0.0

    # Rule 3: Dynamic Baseline Initialization by Verdict & Evidence Quality
    if verdict == "true":
        if academic_count >= 2 and citation_score >= 0.75:
            base = 0.92  # Strong multi-source academic support
        elif academic_count == 1 or citation_score >= 0.55:
            base = 0.78  # Moderate support
        else:
            base = 0.58  # Weak web-only support

    elif verdict == "false":
        if academic_count >= 1 or citation_score >= 0.60:
            base = 0.90  # Strong refutation proof
        else:
            base = 0.75  # Moderate refutation

    elif verdict == "partially_true":
        base = 0.65  # Inherent partial uncertainty baseline

    else:
        base = 0.50

    # Rule 4: Contradiction & Conflict Penalty
    has_contradiction_rel = False
    for claim in response.atomic_claims:
        for rel in claim.evidence_relationships:
            if rel.relationship_type == "contradicts":
                has_contradiction_rel = True
                break

    if contradictions or has_contradiction_rel:
        if verdict in ["true", "partially_true"]:
            base -= 0.25
            logger.info("[Confidence Calibrator] Applied contradiction penalty (-0.25).")

    # Rule 5: Citation Integrity Fine-Tuning
    if citation_score >= 0.80:
        base += 0.05
    elif citation_score < 0.35:
        base -= 0.15

    # Blended calibration (30% raw LLM confidence, 70% evidence-grounded baseline)
    blended = (0.30 * raw_confidence) + (0.70 * base)

    # Clamp strictly between 0.0 and 1.0 rounded to 2 decimal places
    final_confidence = min(1.0, max(0.0, round(blended, 2)))

    logger.info(
        f"[Confidence Calibrator] Claim Verdict: '{verdict}' | Citation Score: {citation_score:.2f} | "
        f"Raw LLM Confidence: {raw_confidence:.2f} -> Calibrated Confidence: {final_confidence:.2f}"
    )
    return final_confidence
