from pathlib import Path

from django.conf import settings
from django.http import Http404

from rag.models import Document


def resolve_document_file(doc: Document) -> Path:
    """Return absolute path to a document PDF; block path traversal."""
    base = settings.DOCUMENTS_DIR.resolve()
    path = (base / doc.filename).resolve()
    if base not in path.parents and path != base:
        raise Http404("Invalid document path.")
    if not path.is_file():
        raise Http404("PDF file not found on server.")
    return path


def document_payload(doc: Document) -> dict:
    path = settings.DOCUMENTS_DIR / doc.filename
    file_size = path.stat().st_size if path.is_file() else None
    return {
        "id": doc.id,
        "title": doc.title,
        "filename": doc.filename,
        "source_type": doc.source_type,
        "source_type_label": doc.get_source_type_display(),
        "page_count": doc.page_count,
        "chunk_count": doc.chunks.count(),
        "ingested_at": doc.ingested_at.isoformat() if doc.ingested_at else None,
        "download_url": f"/api/documents/{doc.id}/download/",
        "downloadable": path.is_file(),
        "file_size_bytes": file_size,
        "file_size_label": _format_size(file_size) if file_size else None,
    }


def _format_size(num_bytes: int) -> str:
    if num_bytes < 1024 * 1024:
        return f"{round(num_bytes / 1024)} KB"
    return f"{round(num_bytes / (1024 * 1024), 1)} MB"
