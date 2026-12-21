"""Chroma vector store — embeddings and similarity search."""

from __future__ import annotations

import chromadb
from django.conf import settings

from rag.models import Chunk, Document

COLLECTION_NAME = "wanar_chunks"


def chroma_id(document_id: int, chunk_index: int) -> str:
    return f"{document_id}_{chunk_index}"


def get_client() -> chromadb.ClientAPI:
    settings.CHROMA_PATH.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(settings.CHROMA_PATH))


def get_collection():
    client = get_client()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def collection_count() -> int:
    return get_collection().count()


def delete_document_vectors(document_id: int) -> None:
    collection = get_collection()
    collection.delete(where={"document_id": document_id})


def live_chunk_ids() -> set[str]:
    return {chunk.chroma_id for chunk in Chunk.objects.only("document_id", "chunk_index")}


def drop_orphan_vectors() -> int:
    """Delete Chroma rows whose document/chunk id is no longer in the database.

    A re-ingest can assign a book a new document id. Old vectors then keep the
    previous id and show up as duplicate or missing citations. Call this after
    ingest, including when unchanged PDFs are skipped.
    """
    collection = get_collection()
    if collection.count() == 0:
        return 0
    stored = collection.get(include=[])
    orphans = [vector_id for vector_id in stored.get("ids") or [] if vector_id not in live_chunk_ids()]
    if orphans:
        collection.delete(ids=orphans)
    return len(orphans)


def sync_document_source_type(document: Document) -> int:
    """Update source_type in Chroma metadata without re-embedding."""
    collection = get_collection()
    results = collection.get(
        where={"document_id": document.id},
        include=["metadatas"],
    )
    ids = results.get("ids") or []
    if not ids:
        return 0
    metas = results.get("metadatas") or []
    collection.update(
        ids=ids,
        metadatas=[
            {**meta, "source_type": document.source_type} for meta in metas
        ],
    )
    return len(ids)


def upsert_chunks(
    document: Document,
    chunks: list[Chunk],
    embeddings: list[list[float]],
) -> None:
    collection = get_collection()
    collection.upsert(
        ids=[chunk.chroma_id for chunk in chunks],
        embeddings=embeddings,
        documents=[chunk.content for chunk in chunks],
        metadatas=[
            {
                "document_id": document.id,
                "chunk_index": chunk.chunk_index,
                "document_title": document.title,
                "source_type": document.source_type,
                "page_start": chunk.page_start,
                "page_end": chunk.page_end,
                "section_title": chunk.section_title or "",
            }
            for chunk in chunks
        ],
    )


def _distance_to_score(distance: float) -> float:
    """Cosine distance → similarity (0–1, higher is better)."""
    return round(max(0.0, 1.0 - distance), 4)


def _meta_to_hit(doc: str, meta: dict, distance: float) -> dict:
    excerpt = doc[:400] + ("…" if len(doc) > 400 else "")
    score = _distance_to_score(distance)
    document_id = int(meta["document_id"])
    chunk_index = int(meta["chunk_index"])
    return {
        "chunk_id": f"{document_id}_{chunk_index}",
        "score": score,
        "semantic_score": score,
        "content": doc,
        "document_id": document_id,
        "document_title": meta["document_title"],
        "source_type": meta["source_type"],
        "page_start": int(meta["page_start"]),
        "page_end": int(meta["page_end"]),
        "section_title": meta.get("section_title") or "",
        "excerpt": excerpt,
    }


def search_vectors(
    query_embedding: list[float],
    *,
    top_k: int = 5,
    source_type: str | None = None,
) -> list[dict]:
    collection = get_collection()
    if collection.count() == 0:
        return []

    where = {"source_type": source_type} if source_type else None
    # Ask for extra neighbors so a stale vector cannot crowd out a live chunk.
    fetch_k = min(collection.count(), max(top_k * 4, top_k + 20))
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=fetch_k,
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    live_ids = live_chunk_ids()
    hits: list[dict] = []
    docs = results.get("documents") or [[]]
    metas = results.get("metadatas") or [[]]
    distances = results.get("distances") or [[]]

    for doc, meta, dist in zip(docs[0], metas[0], distances[0], strict=True):
        hit = _meta_to_hit(doc, meta, dist)
        if hit["chunk_id"] not in live_ids:
            continue
        hits.append(hit)
        if len(hits) >= top_k:
            break
    return hits
