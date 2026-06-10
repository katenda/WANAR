import time
from contextlib import contextmanager

from rag.models import QueryLog


def compact_results(chunks: list[dict]) -> list[dict]:
    return [
        {
            "chunk_id": c.get("chunk_id"),
            "document": c.get("document_title"),
            "source_type": c.get("source_type"),
            "page_start": c.get("page_start"),
            "page_end": c.get("page_end"),
            "score": c.get("score"),
        }
        for c in chunks
    ]


def log_query(
    *,
    query: str,
    endpoint: str,
    chunks: list[dict],
    source_type: str = "",
    top_k: int = 5,
    grounded: bool | None = None,
    latency_ms: int | None = None,
    learner=None,
) -> QueryLog:
    top_score = chunks[0]["score"] if chunks else None
    return QueryLog.objects.create(
        learner=learner,
        query=query,
        endpoint=endpoint,
        source_type=source_type or "",
        top_k=top_k,
        grounded=grounded,
        retrieved_count=len(chunks),
        top_score=top_score,
        results=compact_results(chunks),
        latency_ms=latency_ms,
    )


@contextmanager
def timed():
    start = time.perf_counter()
    yield lambda: int((time.perf_counter() - start) * 1000)
