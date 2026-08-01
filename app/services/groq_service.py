import json
import logging
from groq import Groq

from app.core.config import settings
from app.models.verification import VerifyRequest, VerifyResponse
from app.services.openalex_service import search_openalex
from app.services.tavily_service import search_tavily

logger = logging.getLogger("alethesia.groq")


def get_groq_client() -> Groq | None:
    """Instantiate Groq API client using system configuration. Returns None if key missing."""
    api_key = settings.GROQ_API_KEY
    if not api_key:
        logger.warning("GROQ_API_KEY is not configured in environment settings.")
        return None
    try:
        return Groq(api_key=api_key)
    except Exception as e:
        logger.error(f"Failed to instantiate Groq client: {e}")
        return None


def extract_and_parse_json(content: str) -> VerifyResponse | None:
    """Safely extract JSON string from raw LLM text and validate against VerifyResponse."""
    if not content or not content.strip():
        return None

    cleaned = content.strip()

    # Strip markdown fence blocks if present (e.g. ```json ... ```)
    if "```" in cleaned:
        first_fence = cleaned.find("```")
        first_newline = cleaned.find("\n", first_fence)
        last_fence = cleaned.rfind("```")

        if first_newline != -1 and last_fence > first_newline:
            cleaned = cleaned[first_newline + 1 : last_fence].strip()
        else:
            cleaned = cleaned.replace("```json", "").replace("```", "").strip()

    try:
        return VerifyResponse.model_validate_json(cleaned)
    except Exception:
        try:
            dict_data = json.loads(cleaned)
            return VerifyResponse.model_validate(dict_data)
        except Exception as parse_err:
            logger.warning(f"JSON validation error: {parse_err}")
            return None


def build_fallback_response(claim: str, reason: str, key_sources: list[str] = None) -> VerifyResponse:
    """Construct a safe, schema-compliant fallback VerifyResponse when AI service fails."""
    logger.warning(f"Building fallback response for claim '{claim[:50]}...' Reason: {reason}")
    return VerifyResponse(
        verdict="unverifiable",
        confidence=0.0,
        summary=(
            f"The claim '{claim}' could not be automatically verified at this time due to: {reason}. "
            "Manual review against primary sources is recommended."
        ),
        citation_integrity_score=0.0,
        atomic_claims=[],
        key_sources=key_sources or [],
        contradictions=[],
        limitations=f"Pipeline fallback triggered: {reason}",
    )


def verify_claim_with_groq(request: VerifyRequest) -> VerifyResponse:
    """Execute multi-source retrieval (Tavily + OpenAlex) and evaluate claim using Groq LLM.

    Includes calibrated confidence scoring, structured logging, safe JSON parsing, and fallbacks.
    """
    logger.info(f"[Groq Pipeline] Starting evaluation for claim: '{request.claim[:60]}...'")

    # 1. Retrieve web and academic evidence
    tavily_sources = []
    openalex_sources = []

    try:
        tavily_sources = search_tavily(request.claim)
    except Exception as err:
        logger.warning(f"[Groq Pipeline] Tavily retrieval failed safely: {err}")

    try:
        openalex_sources = search_openalex(request.claim)
    except Exception as err:
        logger.warning(f"[Groq Pipeline] OpenAlex retrieval failed safely: {err}")

    logger.info(
        f"[Groq Pipeline] Retrieval complete. "
        f"Tavily Web Sources: {len(tavily_sources)} | OpenAlex Academic Works: {len(openalex_sources)}"
    )

    collected_urls = []

    # Format Tavily web evidence
    formatted_web_text = ""
    if tavily_sources:
        for idx, src in enumerate(tavily_sources, 1):
            url = src.get("url", "")
            title = src.get("title", "")
            content = src.get("content", "")
            if url:
                collected_urls.append(url)
            formatted_web_text += f"\n[Web Source {idx}] {title} ({url})\nSnippet: {content}\n"
    else:
        formatted_web_text = "No web sources retrieved."

    # Format OpenAlex academic evidence
    formatted_academic_text = ""
    if openalex_sources:
        for idx, work in enumerate(openalex_sources, 1):
            title = work.get("title", "")
            authors = ", ".join(work.get("authors", [])) or "Unknown Authors"
            year = work.get("year", "N/A")
            doi = work.get("doi", "")
            abstract = work.get("abstract", "") or "No abstract provided."
            if doi:
                collected_urls.append(doi)
            formatted_academic_text += (
                f"\n[Academic Paper {idx}] {title} ({year})\n"
                f"Authors: {authors}\n"
                f"DOI/URL: {doi}\n"
                f"Abstract: {abstract[:800]}\n"
            )
    else:
        formatted_academic_text = "No academic papers retrieved."

    client = get_groq_client()
    if not client:
        return build_fallback_response(request.claim, "Groq API key not configured", collected_urls)

    system_prompt = (
        "You are Alethesia, an expert Claim & Citation Integrity Miner.\n\n"
        "EVALUATION & CALIBRATION GUIDELINES:\n"
        "1. GROUNDING: Evaluate the claim truthfulness strictly based on the provided ACADEMIC PAPERS and WEB EVIDENCE.\n"
        "2. SOURCE AUTHORITY: PRIORITIZE PEER-REVIEWED ACADEMIC PAPERS AND DOIS OVER SECONDARY WEB SOURCES.\n"
        "3. EVIDENCE SEPARATION: Break down the claim into at least ONE clear atomic sub-claim in 'atomic_claims'.\n"
        "   - Populate 'evidence' with specific supporting or refuting details.\n"
        "   - Populate 'contradictions' with any conflicting assertions or counter-evidence found in sources.\n"
        "4. CONFIDENCE CALIBRATION (STRICT):\n"
        "   - >0.85: ONLY when multiple independent, highly authoritative peer-reviewed DOIs / official primary sources directly confirm the claim.\n"
        "   - 0.70-0.85: When supported by reliable general web sources or a single academic paper.\n"
        "   - <0.70: When evidence is sparse, indirect, conflicting, or unverified.\n"
        "5. CITATION INTEGRITY SCORE:\n"
        "   - Assign 'citation_integrity_score' (0.0 to 1.0) assessing peer-reviewed authority, direct relevance, and quality of citations.\n"
        "6. CONCISE SUMMARY:\n"
        "   - Provide a clear, factual 1-3 sentence summary synthesizing the evidence.\n\n"
        "CRITICAL REQUIREMENTS:\n"
        "You MUST respond ONLY with a valid JSON object strictly matching this schema:\n"
        "{\n"
        '  "verdict": "true" | "false" | "partially_true" | "unverifiable",\n'
        '  "confidence": float (between 0.0 and 1.0),\n'
        '  "summary": "Clear, concise 1-3 sentence factual synthesis grounded in provided sources.",\n'
        '  "citation_integrity_score": float (between 0.0 and 1.0),\n'
        '  "atomic_claims": [\n'
        "    {\n"
        '      "statement": "Specific sub-claim statement",\n'
        '      "status": "supported" | "refuted" | "unverified",\n'
        '      "evidence": "Evidence extracted from sources",\n'
        '      "citations": ["URL or DOI reference"]\n'
        "    }\n"
        "  ],\n"
        '  "key_sources": ["List of relevant DOIs or web URLs"],\n'
        '  "contradictions": ["Conflicting assertions or counter-evidence"],\n'
        '  "limitations": "Known constraints or null"\n'
        "}"
    )

    user_prompt = (
        f"Claim to verify: {request.claim}\n"
        f"Context: {request.context or 'None provided.'}\n"
        f"User-provided sources: {', '.join(request.sources) if request.sources else 'None provided.'}\n\n"
        f"=== RETRIEVED ACADEMIC EVIDENCE (OPENALEX) ===\n"
        f"{formatted_academic_text}\n"
        f"==============================================\n\n"
        f"=== RETRIEVED WEB EVIDENCE (TAVILY) ===\n"
        f"{formatted_web_text}\n"
        f"=======================================\n"
    )

    # First Attempt
    try:
        logger.info("[Groq Pipeline] Dispatching LLM request to Groq...")
        completion = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.1,
        )

        content = completion.choices[0].message.content
        parsed = extract_and_parse_json(content)

        if parsed:
            logger.info(
                f"[Groq Pipeline] Evaluation successful. Verdict: {parsed.verdict} | "
                f"Confidence: {parsed.confidence:.2f} | Citation Score: {parsed.citation_integrity_score:.2f}"
            )
            if collected_urls:
                parsed.key_sources = list(dict.fromkeys(parsed.key_sources + collected_urls))
            return parsed

        # 1-Shot Retry if JSON parsing failed
        logger.warning("[Groq Pipeline] First completion attempt returned unparseable JSON. Executing 1-shot retry...")
        retry_completion = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
                {"role": "assistant", "content": content or ""},
                {
                    "role": "user",
                    "content": "Your previous response was not valid JSON. Please fix it and respond strictly with valid JSON.",
                },
            ],
            response_format={"type": "json_object"},
            temperature=0.0,
        )

        retry_content = retry_completion.choices[0].message.content
        retry_parsed = extract_and_parse_json(retry_content)

        if retry_parsed:
            logger.info(f"[Groq Pipeline] 1-shot retry successful. Verdict: {retry_parsed.verdict}")
            if collected_urls:
                retry_parsed.key_sources = list(dict.fromkeys(retry_parsed.key_sources + collected_urls))
            return retry_parsed

        logger.error("[Groq Pipeline] 1-shot retry failed to produce valid JSON.")
        return build_fallback_response(request.claim, "Malformed JSON output from model", collected_urls)

    except Exception as e:
        logger.error(f"[Groq Pipeline] API call encountered exception: {str(e)}", exc_info=True)
        return build_fallback_response(request.claim, f"LLM API failure: {str(e)}", collected_urls)
