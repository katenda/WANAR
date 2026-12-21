import hashlib
from pathlib import Path
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from rag.models import Chunk, Document

from .chroma_store import delete_document_vectors, sync_document_source_type, upsert_chunks
from .chunking import chunk_pages
from .embeddings import embed_texts
from .pdf import extract_pages, pdf_metadata
from .text import sanitize_text


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def detect_source_type(filename: str) -> str:
    name = filename.lower()
    if "dementia" in name or "22-1665" in name:
        return Document.SourceType.DEMENTIA
    if "mental health" in name:
        return Document.SourceType.MENTAL_HEALTH
    if "22-1830" in name or "fundamentals" in name or "caregiving" in name:
        return Document.SourceType.FUNDAMENTALS
    return Document.SourceType.OTHER


def document_title(path: Path, meta_title: str) -> str:
    if meta_title:
        return meta_title[:255]
    stem = path.stem.replace("_", " ").strip()
    return stem[:255] or path.name


def ingest_pdf(
    pdf_path: Path,
    *,
    force: bool = False,
    dry_run: bool = False,
) -> dict:
    """Load one curriculum PDF into document and chunk rows, then embed chunks.

    The file hash skips unchanged PDFs. force=True deletes old chunks and
    re-ingests. dry_run=True reports what would be stored without writing.
    """
    pdf_path = pdf_path.resolve()
    if not pdf_path.is_file():
        raise FileNotFoundError(pdf_path)

    file_hash = file_sha256(pdf_path)
    meta = pdf_metadata(pdf_path)
    pages = extract_pages(pdf_path)
    text_chunks = chunk_pages(
        pages,
        chunk_size=getattr(settings, "RAG_CHUNK_SIZE", 1000),
        overlap=getattr(settings, "RAG_CHUNK_OVERLAP", 150),
    )

    summary = {
        "filename": pdf_path.name,
        "pages_with_text": len(pages),
        "page_count": meta["page_count"],
        "chunks": len(text_chunks),
        "skipped": False,
        "dry_run": dry_run,
    }

    existing = Document.objects.filter(filename=pdf_path.name).first()
    if existing and existing.file_hash == file_hash and not force:
        expected_type = detect_source_type(pdf_path.name)
        if existing.source_type != expected_type:
            existing.source_type = expected_type
            existing.save(update_fields=["source_type", "updated_at"])
            summary["source_type_synced"] = sync_document_source_type(existing)
        summary["skipped"] = True
        summary["reason"] = "unchanged"
        return summary

    if dry_run:
        return summary

    title = document_title(pdf_path, meta["title"])
    source_type = detect_source_type(pdf_path.name)

    with transaction.atomic():
        if existing:
            delete_document_vectors(existing.id)
            existing.chunks.all().delete()
            doc = existing
            doc.title = title
            doc.source_type = source_type
            doc.file_hash = file_hash
            doc.page_count = meta["page_count"]
            doc.ingested_at = timezone.now()
            doc.save()
        else:
            doc = Document.objects.create(
                title=title,
                filename=pdf_path.name,
                source_type=source_type,
                file_hash=file_hash,
                page_count=meta["page_count"],
                ingested_at=timezone.now(),
            )

        texts = [sanitize_text(c.content) for c in text_chunks]
        from .embeddings import _get_cached  # noqa: PLC0415

        cached_count = sum(1 for t in texts if _get_cached(t))
        embeddings = embed_texts(texts)
        summary["embeddings_cached"] = cached_count
        summary["embeddings_fetched"] = len(texts) - cached_count

        chunk_rows = [
            Chunk(
                document=doc,
                content=texts[idx],
                page_start=tc.page_start,
                page_end=tc.page_end,
                section_title=sanitize_text(tc.section_title),
                chunk_index=idx,
                token_count=tc.token_count,
            )
            for idx, tc in enumerate(text_chunks)
        ]
        Chunk.objects.bulk_create(chunk_rows, batch_size=100)
        upsert_chunks(doc, chunk_rows, embeddings)

    summary["document_id"] = doc.id
    summary["ingested_at"] = doc.ingested_at.astimezone(ZoneInfo(settings.TIME_ZONE)).isoformat()
    return summary
