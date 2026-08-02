import logging
from fastapi import APIRouter

from app.models.verification import VerifyRequest, VerifyResponse
from app.services.cache_service import get_cached_verification, set_cached_verification
from app.services.groq_service import async_verify_claim_with_groq, verify_claim_with_groq

logger = logging.getLogger("alethesia.api")
router = APIRouter()


@router.post("/verify", response_model=VerifyResponse, tags=["Verification"])
async def verify_claim(payload: VerifyRequest) -> VerifyResponse:
    """Analyze a claim using Groq LLM grounded in web (Tavily) & academic (OpenAlex) evidence with Redis caching."""
    claim_summary = payload.claim[:60] + "..." if len(payload.claim) > 60 else payload.claim
    logger.info(f"[Verify Endpoint] Request received for claim: '{claim_summary}'")

    # 1. Check Redis cache first
    cached_response = get_cached_verification(claim=payload.claim, context=payload.context)
    if cached_response:
        logger.info(
            f"[Verify Endpoint] Returning cached result | Verdict: {cached_response.verdict} | "
            f"Confidence: {cached_response.confidence:.2f} | Citation Score: {cached_response.citation_integrity_score:.2f}"
        )
        return cached_response

    # 2. Run full multi-source retrieval + Groq verification pipeline
    logger.info("[Verify Endpoint] Cache miss - executing multi-source verification pipeline.")
    response = verify_claim_with_groq(payload)



    # 3. Store result in Redis cache for subsequent duplicate requests
    if response and response.verdict != "unverifiable":
        set_cached_verification(claim=payload.claim, response=response, context=payload.context)

    logger.info(
        f"[Verify Endpoint] Pipeline finished | Verdict: {response.verdict} | "
        f"Confidence: {response.confidence:.2f} | Citation Score: {response.citation_integrity_score:.2f}"
    )

    return response
