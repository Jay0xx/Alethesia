import logging
import httpx

logger = logging.getLogger("alethesia.openalex")


def reconstruct_abstract(inverted_index: dict | None) -> str:
    """Reconstruct plain text abstract from OpenAlex inverted index dictionary."""
    if not inverted_index or not isinstance(inverted_index, dict):
        return ""
    pos_map = {}
    for word, positions in inverted_index.items():
        if isinstance(positions, list):
            for pos in positions:
                pos_map[pos] = word
    if not pos_map:
        return ""
    sorted_positions = sorted(pos_map.keys())
    return " ".join(pos_map[p] for p in sorted_positions)


def search_openalex(query: str, max_results: int = 5) -> list[dict]:
    """Query the OpenAlex REST API for peer-reviewed academic publications and works.

    Returns a list of structured academic work items containing:
      - 'title': Paper or publication title
      - 'authors': List of author names
      - 'year': Publication year
      - 'abstract': Reconstructed abstract text
      - 'doi': DOI link or primary landing page URL
      - 'type': Work type (e.g. journal-article, book, preprint)
    """
    cleaned_query = query.strip()
    if not cleaned_query:
        return []

    url = "https://api.openalex.org/works"
    params = {
        "search": cleaned_query,
        "per-page": max_results,
    }
    headers = {
        "User-Agent": "Alethesia-Claim-Miner/1.0 (mailto:info@alethesia.ai)"
    }

    try:
        logger.info(f"Querying OpenAlex academic works for: '{cleaned_query[:60]}...'")
        with httpx.Client(timeout=10.0) as client:
            response = client.get(url, params=params, headers=headers)
            if response.status_code != 200:
                logger.warning(f"OpenAlex API returned HTTP {response.status_code}")
                return []
            data = response.json()
            results = data.get("results", [])

            works = []
            for item in results:
                title = item.get("title") or item.get("display_name") or "Untitled Academic Work"
                publication_year = item.get("publication_year")

                # Extract top authors
                authorships = item.get("authorships", [])
                author_names = []
                for auth in authorships[:5]:
                    name = auth.get("author", {}).get("display_name")
                    if name:
                        author_names.append(name)

                # Reconstruct abstract
                abstract = reconstruct_abstract(item.get("abstract_inverted_index"))

                # Extract DOI / landing URL / OpenAlex ID
                doi = item.get("doi")
                primary_location = item.get("primary_location") or {}
                landing_url = primary_location.get("landing_page_url") or primary_location.get("pdf_url")
                openalex_id = item.get("id")

                work_url = doi or landing_url or openalex_id or ""

                works.append(
                    {
                        "title": title,
                        "authors": author_names,
                        "year": publication_year,
                        "abstract": abstract,
                        "doi": work_url,
                        "type": item.get("type", "article"),
                    }
                )
            logger.info(f"OpenAlex search retrieved {len(works)} academic works.")
            return works
    except Exception as e:
        logger.error(f"OpenAlex search encountered error: {str(e)}", exc_info=True)
        return []
