import re

from django.conf import settings

from .chroma_store import search_vectors
from .embeddings import embed_query


def _keyword_boost(query: str, hit: dict) -> float:
    """Nudge score up when query terms appear in the chunk (helps curriculum jargon)."""
    terms = list(dict.fromkeys(t.lower() for t in re.findall(r"[a-zA-Z]{4,}", query)))
    if not terms:
        return hit["score"]
    content = hit["content"].lower()
    compact = re.sub(r"\s+", "", content)
    matches = sum(
        1 for term in terms if term in content or term in compact
    )
    if not matches:
        return hit["score"]
    ratio = matches / len(terms)
    boost = 0.10 + 0.18 * ratio
    return round(min(1.0, hit["score"] + boost), 4)


def retrieve(
    query: str,
    *,
    top_k: int | None = None,
    source_type: str | None = None,
    min_score: float | None = None,
    hybrid: bool | None = None,  # kept for API compat; ignored
) -> list[dict]:
    """Return the top-k curriculum chunks for a study question.

    Steps: embed the question, search the vector index, apply a small keyword
    boost for curriculum terms, sort by the boosted score, then drop hits below
    RAG_MIN_SCORE. source_type optionally restricts the search to one book.
    """
    top_k = top_k or getattr(settings, "RAG_TOP_K", 5)
    min_score = min_score if min_score is not None else getattr(settings, "RAG_MIN_SCORE", 0.58)

    query_embedding = embed_query(query)
    hits = search_vectors(query_embedding, top_k=top_k, source_type=source_type)
    for hit in hits:
        semantic = hit["score"]
        boosted = _keyword_boost(query, hit)
        hit["semantic_score"] = semantic
        hit["score"] = boosted
    hits.sort(key=lambda h: h["score"], reverse=True)
    return [h for h in hits if h["score"] >= min_score]
