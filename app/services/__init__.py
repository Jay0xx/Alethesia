"""Services package for web/academic retrieval, caching, and LLM claim verification."""

from app.services.cache_service import (
    generate_cache_key,
    get_cached_verification,
    set_cached_verification,
)
from app.services.groq_service import verify_claim_with_groq
from app.services.openalex_service import search_openalex
from app.services.tavily_service import search_tavily

__all__ = [
    "verify_claim_with_groq",
    "search_tavily",
    "search_openalex",
    "generate_cache_key",
    "get_cached_verification",
    "set_cached_verification",
]
