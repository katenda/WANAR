from django.conf import settings


def is_grounded(chunks: list[dict], min_score: float | None = None) -> bool:
    if not chunks:
        return False
    min_score = min_score if min_score is not None else getattr(settings, "RAG_MIN_SCORE", 0.58)
    top = chunks[0]
    semantic = top.get("semantic_score", top.get("score", 0))
    boosted = top.get("score", semantic)
    if semantic >= min_score:
        return True
    # Curriculum jargon: keyword overlap rescued a weak semantic hit
    return (
        boosted >= min_score
        and semantic >= 0.28
        and (boosted - semantic) >= 0.15
    )
