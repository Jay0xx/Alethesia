import logging
from tavily import TavilyClient

from app.core.config import settings

logger = logging.getLogger("alethesia.tavily")


def search_tavily(query: str, max_results: int = 5) -> list[dict[str, str]]:
    """Query Tavily API for real-time web search results relevant to a claim.

    Returns a list of dictionaries containing:
      - 'title': Page or article title
      - 'url': Direct web link
      - 'content': Extracted snippet/text content
    """
    api_key = settings.TAVILY_API_KEY
    if not api_key:
        logger.warning("TAVILY_API_KEY is missing in settings. Skipping web retrieval.")
        return []

    try:
        logger.info(f"Querying Tavily web search for: '{query[:60]}...'")
        tavily_client = TavilyClient(api_key=api_key)
        response = tavily_client.search(
            query=query,
            max_results=max_results,
            search_depth="basic",
        )
        results = response.get("results", [])

        sources = []
        for item in results:
            sources.append(
                {
                    "title": item.get("title", "Untitled Source"),
                    "url": item.get("url", ""),
                    "content": item.get("content", ""),
                }
            )
        logger.info(f"Tavily search retrieved {len(sources)} web sources.")
        return sources
    except Exception as e:
        logger.error(f"Tavily search encountered error: {str(e)}", exc_info=True)
        return []
