import logging
import re
from typing import Any, Sequence

logger = logging.getLogger("alethesia.citation_scorer")

# Tier 1: Premier Peer-Reviewed Journals & Government Scientific Authorities
TIER1_DOMAINS = [
    "nature.com",
    "science.org",
    "cell.com",
    "thelancet.com",
    "ncbi.nlm.nih.gov",
    "pubmed.ncbi.nlm.nih.gov",
    "cdc.gov",
    "who.int",
    "nasa.gov",
]

# Tier 2: Academic Institutions, DOIs, & Scientific Publishers
TIER2_DOMAINS = [
    "doi.org",
    ".edu",
    ".gov",
    ".org",
    "sciencedirect.com",
    "springer.com",
    "wiley.com",
    "bmj.com",
    "ieee.org",
    "plos.org",
    "arxiv.org",
    "biorxiv.org",
]


def extract_domain(url: str) -> str:
    """Extract domain host name from a URL string."""
    if not url:
        return ""
    cleaned = url.lower().strip()
    cleaned = re.sub(r"^https?://", "", cleaned)
    parts = cleaned.split("/")
    return parts[0] if parts else ""


def is_tier1_domain(url: str) -> bool:
    """Check if URL belongs to premier Tier 1 scientific/government authority."""
    domain = extract_domain(url)
    return any(p in domain for p in TIER1_DOMAINS) if domain else False


def is_authoritative_domain(url: str) -> bool:
    """Check if URL host belongs to an authoritative domain or TLD."""
    domain = extract_domain(url)
    if not domain:
        return False
    return any(p in domain for p in TIER1_DOMAINS) or any(p in domain for p in TIER2_DOMAINS)


def calculate_relevance_score(claim: str, text_corpus: str) -> float:
    """Calculate keyword overlap ratio between a claim and source text corpus."""
    if not claim or not text_corpus:
        return 0.0

    claim_words = set(re.findall(r"\b[a-zA-Z0-9]{3,}\b", claim.lower()))
    if not claim_words:
        return 0.0

    corpus_words = set(re.findall(r"\b[a-zA-Z0-9]{3,}\b", text_corpus.lower()))
    matched_words = claim_words.intersection(corpus_words)
    return min(1.0, len(matched_words) / len(claim_words))


def calculate_deterministic_citation_score(
    claim: str,
    web_sources: Sequence[dict[str, Any]] | None = None,
    academic_sources: Sequence[dict[str, Any]] | None = None,
) -> float:
    """Calculate a sensitive, multi-tiered deterministic base citation score (0.0 to 1.0).

    Dynamic Score Range:
      - 3+ Premier Tier 1 Academic DOIs + Recent + Relevant : 0.85 - 0.98
      - 1-2 Academic DOIs / High Authority Web               : 0.55 - 0.75
      - Web Sources Only (No DOIs, generic TLDs)              : 0.15 - 0.40
      - Empty or Irrelevant Sources                           : 0.00 - 0.10
    """
    web_sources = web_sources or []
    academic_sources = academic_sources or []

    if not web_sources and not academic_sources:
        logger.info("[Citation Scorer] No sources provided. Deterministic score: 0.00")
        return 0.0

    score = 0.0
    academic_count = 0
    tier1_count = 0
    tier2_count = 0
    recent_count = 0
    all_corpus_text = []

    for work in academic_sources:
        doi = work.get("doi", "")
        work_type = work.get("type", "").lower()
        title = work.get("title", "")
        abstract = work.get("abstract", "")
        year = work.get("year")

        all_corpus_text.append(f"{title} {abstract}")

        if doi or work_type in ["journal-article", "article", "book", "preprint"]:
            academic_count += 1
            if is_tier1_domain(doi):
                tier1_count += 1
            elif is_authoritative_domain(doi):
                tier2_count += 1

        if year and isinstance(year, int) and year >= 2020:
            recent_count += 1

    for src in web_sources:
        url = src.get("url", "")
        title = src.get("title", "")
        content = src.get("content", "")
        all_corpus_text.append(f"{title} {content}")

        if is_tier1_domain(url):
            tier1_count += 1
        elif is_authoritative_domain(url):
            tier2_count += 1

    # 1. Academic DOI Presence Component (Max 0.55)
    if academic_count >= 3:
        academic_bonus = 0.55
    elif academic_count == 2:
        academic_bonus = 0.45
    elif academic_count == 1:
        academic_bonus = 0.30
    else:
        academic_bonus = 0.05  # Web-only ceiling cap

    score += academic_bonus

    # 2. Multi-Tier Authority Component (Max 0.25)
    authority_bonus = min(0.25, (tier1_count * 0.12) + (tier2_count * 0.06))
    score += authority_bonus

    # 3. Recency Component (Max 0.10)
    recency_bonus = min(0.10, recent_count * 0.04)
    score += recency_bonus

    # 4. Claim Relevance Component (Max 0.10)
    combined_corpus = " ".join(all_corpus_text)
    relevance_ratio = calculate_relevance_score(claim, combined_corpus)
    relevance_bonus = relevance_ratio * 0.10
    score += relevance_bonus

    final_det_score = min(1.0, max(0.0, round(score, 4)))

    logger.info(
        f"[Citation Scorer] Academic: {academic_bonus:.2f}, Authority: {authority_bonus:.2f}, "
        f"Recency: {recency_bonus:.2f}, Relevance: {relevance_bonus:.2f} => Total Deterministic: {final_det_score:.4f}"
    )
    return final_det_score


def compute_final_citation_integrity_score(
    claim: str,
    web_sources: Sequence[dict[str, Any]] | None = None,
    academic_sources: Sequence[dict[str, Any]] | None = None,
    llm_score: float = 0.0,
    deterministic_weight: float = 0.70,
) -> float:
    """Blend deterministic feature score (70%) with LLM suggested score (30%) and clamp to [0.0, 1.0]."""
    web_sources = web_sources or []
    academic_sources = academic_sources or []

    clamped_llm = min(1.0, max(0.0, float(llm_score or 0.0)))
    det_score = calculate_deterministic_citation_score(claim, web_sources, academic_sources)

    if not web_sources and not academic_sources:
        logger.info("[Citation Scorer] Zero sources retrieved. Final citation integrity score: 0.00")
        return 0.0

    llm_weight = 1.0 - deterministic_weight
    blended = (deterministic_weight * det_score) + (llm_weight * clamped_llm)
    final_score = min(1.0, max(0.0, round(blended, 2)))

    logger.info(
        f"[Citation Scorer] Deterministic (70%): {det_score:.2f} | LLM (30%): {clamped_llm:.2f} "
        f"=> Final Citation Integrity Score: {final_score:.2f}"
    )
    return final_score
