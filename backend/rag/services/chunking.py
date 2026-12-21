from dataclasses import dataclass

import tiktoken

from .pdf import PageText
from .text import guess_section_title

_ENCODER = tiktoken.get_encoding("cl100k_base")


@dataclass
class TextChunk:
    content: str
    page_start: int
    page_end: int
    section_title: str
    token_count: int


def count_tokens(text: str) -> int:
    return len(_ENCODER.encode(text))


def chunk_pages(
    pages: list[PageText],
    *,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> list[TextChunk]:
    """Merge PDF pages into overlapping chunks of about chunk_size tokens.

    Paragraphs keep their page numbers, so each chunk stores page_start and
    page_end. Those bounds are the citation range used by retrieval eval and
    by the numbered source headers. Overlap copies the tail of the previous
    chunk so a sentence split across a boundary is still searchable.
    """
    if not pages:
        return []

    # (page_number, paragraph)
    paragraphs: list[tuple[int, str]] = []
    for page in pages:
        for para in page.text.split("\n\n"):
            para = para.strip()
            if para:
                paragraphs.append((page.page_number, para))

    chunks: list[TextChunk] = []
    current_parts: list[tuple[int, str]] = []
    current_tokens = 0

    def flush():
        nonlocal current_parts, current_tokens
        if not current_parts:
            return
        content = "\n\n".join(p for _, p in current_parts)
        pages_in_chunk = [p for p, _ in current_parts]
        chunks.append(
            TextChunk(
                content=content,
                page_start=min(pages_in_chunk),
                page_end=max(pages_in_chunk),
                section_title=guess_section_title(content),
                token_count=count_tokens(content),
            )
        )

    def overlap_tail() -> list[tuple[int, str]]:
        """Keep trailing paragraphs up to overlap token budget."""
        tail: list[tuple[int, str]] = []
        tokens = 0
        for page_num, para in reversed(current_parts):
            pt = count_tokens(para)
            if tokens + pt > overlap and tail:
                break
            tail.insert(0, (page_num, para))
            tokens += pt
            if tokens >= overlap:
                break
        return tail

    for page_num, para in paragraphs:
        para_tokens = count_tokens(para)

        if para_tokens > chunk_size:
            flush()
            current_parts = []
            current_tokens = 0
            chunks.append(
                TextChunk(
                    content=para,
                    page_start=page_num,
                    page_end=page_num,
                    section_title=guess_section_title(para),
                    token_count=para_tokens,
                )
            )
            continue

        if current_tokens + para_tokens > chunk_size and current_parts:
            flush()
            current_parts = overlap_tail()
            current_tokens = sum(count_tokens(p) for _, p in current_parts)

        current_parts.append((page_num, para))
        current_tokens += para_tokens

    flush()
    return chunks
