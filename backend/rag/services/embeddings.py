import hashlib
import re
import time
from typing import Sequence

from django.conf import settings
from openai import OpenAI, RateLimitError

from rag.models import EmbeddingCache


class EmbeddingError(Exception):
    pass


class QuotaExhaustedError(EmbeddingError):
    pass


def _client() -> OpenAI:
    if not settings.OPENAI_API_KEY:
        raise EmbeddingError("OPENAI_API_KEY is not set")
    return OpenAI(api_key=settings.OPENAI_API_KEY)


def _text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _get_cached(text: str) -> list[float] | None:
    h = _text_hash(text)
    row = EmbeddingCache.objects.filter(
        content_hash=h,
        model_name=settings.OPENAI_EMBEDDING_MODEL,
        dimensions=settings.EMBEDDING_DIMENSIONS,
    ).first()
    return list(row.embedding) if row else None


def _save_cached(text: str, embedding: list[float]) -> None:
    EmbeddingCache.objects.update_or_create(
        content_hash=_text_hash(text),
        defaults={
            "embedding": embedding,
            "model_name": settings.OPENAI_EMBEDDING_MODEL,
            "dimensions": settings.EMBEDDING_DIMENSIONS,
        },
    )


def embed_texts(
    texts: Sequence[str],
    *,
    batch_size: int | None = None,
) -> list[list[float]]:
    """Embed texts with OpenAI; uses SQLite cache to avoid repeat API calls."""
    batch_size = batch_size or getattr(settings, "RAG_EMBED_BATCH_SIZE", 32)
    client = _client()

    results: list[list[float] | None] = [None] * len(texts)
    pending: list[tuple[int, str]] = []

    for i, text in enumerate(texts):
        cached = _get_cached(text)
        if cached is not None:
            results[i] = cached
        else:
            pending.append((i, text))

    for start in range(0, len(pending), batch_size):
        batch_items = pending[start : start + batch_size]
        batch_texts = [t for _, t in batch_items]
        embeddings = _embed_batch_with_retry(client, batch_texts)
        for (idx, text), emb in zip(batch_items, embeddings, strict=True):
            results[idx] = emb
            _save_cached(text, emb)
        if start + batch_size < len(pending):
            time.sleep(0.3)

    return [r for r in results if r is not None]


def embed_query(text: str) -> list[float]:
    cached = _get_cached(text)
    if cached is not None:
        return cached
    return embed_texts([text])[0]


def _embed_batch_with_retry(client: OpenAI, batch: list[str], max_retries: int = 6) -> list[list[float]]:
    delay = 2.0
    last_error: Exception | None = None

    for attempt in range(max_retries):
        try:
            response = client.embeddings.create(
                model=settings.OPENAI_EMBEDDING_MODEL,
                input=batch,
                dimensions=settings.EMBEDDING_DIMENSIONS,
            )
            return [item.embedding for item in response.data]
        except RateLimitError as exc:
            if _is_daily_quota(exc):
                raise QuotaExhaustedError(_quota_help_message(exc)) from exc
            last_error = exc
            if attempt >= max_retries - 1:
                break
            delay = _retry_delay(exc, delay)
            time.sleep(delay)
        except Exception as exc:
            last_error = exc
            if attempt >= max_retries - 1:
                break
            delay = _retry_delay(exc, delay)
            time.sleep(delay)

    raise EmbeddingError(f"Embedding failed after {max_retries} retries: {last_error}") from last_error


def _is_daily_quota(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "insufficient_quota" in msg or "billing" in msg


def _quota_help_message(exc: Exception) -> str:
    return (
        "OpenAI embedding quota or billing limit reached.\n"
        "Check usage: https://platform.openai.com/usage\n"
        "Cached embeddings are saved — retries reuse cached chunks.\n"
        f"API detail: {exc}"
    )


def _retry_delay(exc: Exception, current: float) -> float:
    message = str(exc)
    if "429" in message or "rate" in message.lower():
        match = re.search(r"retry in (\d+(?:\.\d+)?)s", message, re.I)
        if match:
            return float(match.group(1)) + 1.0
        return min(max(current * 2, 5.0), 60.0)
    return min(current * 2, 30.0)
