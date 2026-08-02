import asyncio
import logging
import time
from typing import Any

from app.services.openalex_service import search_openalex
from app.services.tavily_service import search_tavily

logger = logging.getLogger("alethesia.retrieval")


async def _fetch_tavily(query: str, max_results: int = 5) -> tuple[list[dict[str, str]], float, bool]:
    """Execute Tavily web search asynchronously in a thread pool and log execution duration."""
    start_time = time.perf_counter()
    try:
        results = await asyncio.to_thread(search_tavily, query, max_results)
        duration = time.perf_counter() - start_time
        logger.info(f"[Retrieval - Tavily] Completed in {duration:.3f}s | Success: True | Retrieved: {len(results)} items")
        return results, duration, True
    except Exception as err:
        duration = time.perf_counter() - start_time
        logger.error(f"[Retrieval - Tavily] Failed in {duration:.3f}s | Success: False | Error: {err}")
        return [], duration, False


async def _fetch_openalex(query: str, max_results: int = 5) -> tuple[list[dict[str, Any]], float, bool]:
    """Execute OpenAlex academic search asynchronously in a thread pool and log execution duration."""
    start_time = time.perf_counter()
    try:
        results = await asyncio.to_thread(search_openalex, query, max_results)
        duration = time.perf_counter() - start_time
        logger.info(f"[Retrieval - OpenAlex] Completed in {duration:.3f}s | Success: True | Retrieved: {len(results)} items")
        return results, duration, True
    except Exception as err:
        duration = time.perf_counter() - start_time
        logger.error(f"[Retrieval - OpenAlex] Failed in {duration:.3f}s | Success: False | Error: {err}")
        return [], duration, False


async def retrieve_sources_concurrently(
    query: str, max_results: int = 5
) -> dict[str, Any]:
    """Retrieve web (Tavily) and academic (OpenAlex) evidence concurrently using asyncio.gather.

    Returns a dictionary containing:
      - 'tavily_sources': list of web source dicts
      - 'openalex_sources': list of academic work dicts
      - 'tavily_duration': float seconds
      - 'openalex_duration': float seconds
      - 'total_duration': float seconds
      - 'tavily_success': bool
      - 'openalex_success': bool
    """
    logger.info(f"[Retrieval Pipeline] Starting concurrent retrieval for query: '{query[:60]}...'")
    total_start = time.perf_counter()

    # Launch both retrieval tasks concurrently using asyncio.gather
    (tavily_sources, tavily_duration, tavily_success), (openalex_sources, openalex_duration, openalex_success) = await asyncio.gather(
        _fetch_tavily(query, max_results),
        _fetch_openalex(query, max_results),
    )

    total_duration = time.perf_counter() - total_start
    estimated_sequential = tavily_duration + openalex_duration
    time_saved = max(0.0, estimated_sequential - total_duration)

    logger.info(
        f"[Retrieval Pipeline] Concurrent retrieval finished in {total_duration:.3f}s. "
        f"Tavily: {tavily_duration:.3f}s ({'OK' if tavily_success else 'FAILED'}, {len(tavily_sources)} items) | "
        f"OpenAlex: {openalex_duration:.3f}s ({'OK' if openalex_success else 'FAILED'}, {len(openalex_sources)} items) | "
        f"Est. Time Saved vs Sequential: {time_saved:.3f}s"
    )

    return {
        "tavily_sources": tavily_sources,
        "openalex_sources": openalex_sources,
        "tavily_duration": tavily_duration,
        "openalex_duration": openalex_duration,
        "total_duration": total_duration,
        "tavily_success": tavily_success,
        "openalex_success": openalex_success,
    }
