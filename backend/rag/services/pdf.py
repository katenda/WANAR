from dataclasses import dataclass
from pathlib import Path

import fitz

from .text import clean_page_text


@dataclass
class PageText:
    page_number: int  # 1-based
    text: str


def extract_pages(pdf_path: Path) -> list[PageText]:
    """Extract text from each page of a PDF."""
    pages: list[PageText] = []
    with fitz.open(pdf_path) as doc:
        for i, page in enumerate(doc):
            raw = page.get_text("text") or ""
            cleaned = clean_page_text(raw)
            if cleaned:
                pages.append(PageText(page_number=i + 1, text=cleaned))
    return pages


def pdf_metadata(pdf_path: Path) -> dict:
    with fitz.open(pdf_path) as doc:
        meta = doc.metadata or {}
        return {
            "title": (meta.get("title") or "").strip(),
            "page_count": doc.page_count,
        }
