import re
import time

from django.conf import settings
from openai import OpenAI, RateLimitError

from .embeddings import _client


class GenerationError(Exception):
    pass


SYSTEM_INSTRUCTION = """You are a study assistant for Washington State Nursing Assistant Registered (NAR) and caregiver certification training.

Rules:
- Answer ONLY using the provided curriculum context.
- If the context does not contain enough information, say you do not know and suggest what topic to study.
- Cite the document title and page number(s) in your answer when possible.
- Be clear and concise, suitable for exam preparation.
- Do not invent regulations, timelines, or clinical facts not supported by the context.
- This is a study aid, not official DOH/DSHS guidance."""


def build_context_block(chunks: list[dict], max_chars: int) -> str:
    """Turn retrieved chunks into numbered sources the model can cite.

    Source numbers start at 1 and match the order of `chunks`. Each header
    carries the document title and page range so a citation can be checked
    against the chunk row. Stops before exceeding max_chars, but always keeps
    the first chunk.
    """
    blocks: list[str] = []
    used = 0
    for i, chunk in enumerate(chunks, start=1):
        page = chunk["page_start"]
        if chunk["page_end"] != chunk["page_start"]:
            page = f"{chunk['page_start']}-{chunk['page_end']}"
        header = f"[Source {i}: {chunk['document_title']}, p. {page}]"
        if chunk.get("section_title"):
            header += f" — {chunk['section_title']}"
        body = chunk["content"].strip()
        block = f"{header}\n{body}"
        if used + len(block) > max_chars and blocks:
            break
        blocks.append(block)
        used += len(block) + 2
    return "\n\n".join(blocks)


def format_sources(chunks: list[dict]) -> list[dict]:
    seen: set[tuple] = set()
    sources: list[dict] = []
    for chunk in chunks:
        key = (chunk["document_id"], chunk["page_start"], chunk["page_end"])
        if key in seen:
            continue
        seen.add(key)
        page = chunk["page_start"]
        if chunk["page_end"] != chunk["page_start"]:
            page_label = f"{chunk['page_start']}-{chunk['page_end']}"
        else:
            page_label = str(chunk["page_start"])
        sources.append(
            {
                "document": chunk["document_title"],
                "source_type": chunk["source_type"],
                "page": page,
                "page_label": page_label,
                "section_title": chunk.get("section_title") or "",
                "score": chunk.get("score"),
                "excerpt": chunk.get("excerpt", ""),
            }
        )
    return sources


def generate_answer(
    question: str,
    chunks: list[dict],
    *,
    no_context: bool = False,
    tutor_context: str = "",
) -> str:
    if no_context:
        user_prompt = (
            f"Question: {question}\n\n"
            "No relevant curriculum context was found in the knowledge base for this question. "
            "Politely explain that you could not find this topic in the ingested DSHS training PDFs. "
            "Suggest rephrasing, picking a curriculum topic, or checking official DOH/DSHS resources. "
            "Do not make up facts."
        )
    else:
        context = build_context_block(
            chunks,
            max_chars=getattr(settings, "RAG_MAX_CONTEXT_CHARS", 24000),
        )
        user_prompt = (
            f"Curriculum context:\n{context}\n\n"
            f"Student question: {question}\n\n"
            "Answer using only the context above. Include citations (document + page)."
        )

    return _generate_with_retry(user_prompt, tutor_context=tutor_context)


def _generate_with_retry(
    user_prompt: str,
    *,
    tutor_context: str = "",
    max_retries: int = 4,
) -> str:
    client = _client()
    delay = 2.0
    last_error: Exception | None = None

    system = SYSTEM_INSTRUCTION
    if tutor_context:
        system = f"{SYSTEM_INSTRUCTION}\n\n---\nLearner guidance:\n{tutor_context}"

    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=settings.OPENAI_CHAT_MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.3,
            )
            text = (response.choices[0].message.content or "").strip()
            if not text:
                raise GenerationError("Empty response from OpenAI")
            return text
        except RateLimitError as exc:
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

    raise GenerationError(f"Generation failed: {last_error}") from last_error


def _retry_delay(exc: Exception, current: float) -> float:
    message = str(exc)
    if "429" in message or "rate" in message.lower():
        match = re.search(r"retry in (\d+(?:\.\d+)?)s", message, re.I)
        if match:
            return float(match.group(1)) + 1.0
        return min(current * 2, 60.0)
    return min(current * 2, 30.0)
