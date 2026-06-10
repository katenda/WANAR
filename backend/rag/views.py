from django.conf import settings
from django.http import FileResponse, Http404
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from accounts.authentication import LearnerTokenAuthentication

from .models import ChatMessage, ChatSession, Document, QueryLog
from .services.chat import answer_question
from .services.documents import document_payload, resolve_document_file
from .services.knowledge_base import get_knowledge_base
from .services.chroma_store import collection_count
from .services.embeddings import EmbeddingError
from .services.generation import GenerationError
from .services.grounding import is_grounded
from .services.logging import log_query, timed
from .services.retrieval import retrieve


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health(request):
    return Response(
        {
            "status": "ok",
            "storage": "sqlite + chroma",
            "llm_provider": "openai",
            "openai_configured": bool(settings.OPENAI_API_KEY),
            "embedding_dimensions": settings.EMBEDDING_DIMENSIONS,
            "chat_model": settings.OPENAI_CHAT_MODEL,
            "embedding_model": settings.OPENAI_EMBEDDING_MODEL,
            "vector_count": collection_count(),
            "min_score": settings.RAG_MIN_SCORE,
        }
    )


@api_view(["GET"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def knowledge_base(request):
    return Response(get_knowledge_base())


@api_view(["GET"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def document_list(request):
    documents = Document.objects.all().order_by("title")
    return Response([document_payload(doc) for doc in documents])


@api_view(["GET"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def document_download(request, document_id: int):
    doc = Document.objects.filter(pk=document_id).first()
    if not doc:
        return Response({"detail": "Document not found."}, status=status.HTTP_404_NOT_FOUND)
    try:
        path = resolve_document_file(doc)
    except Http404:
        return Response({"detail": "PDF file not available."}, status=status.HTTP_404_NOT_FOUND)
    return FileResponse(
        path.open("rb"),
        as_attachment=True,
        filename=doc.filename,
        content_type="application/pdf",
    )


@api_view(["GET"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def search(request):
    query = (request.query_params.get("q") or "").strip()
    if not query:
        return Response(
            {"detail": "q query parameter is required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        top_k = min(int(request.query_params.get("top_k", 5)), 20)
    except ValueError:
        top_k = 5

    source_type = request.query_params.get("source_type") or None

    with timed() as elapsed_ms:
        try:
            results = retrieve(query, top_k=top_k, source_type=source_type)
        except EmbeddingError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    log_query(
        query=query,
        endpoint=QueryLog.Endpoint.SEARCH,
        chunks=results,
        source_type=source_type or "",
        top_k=top_k,
        grounded=is_grounded(results),
        latency_ms=elapsed_ms(),
        learner=request.user,
    )

    return Response({"query": query, "results": results, "grounded": is_grounded(results)})


def _get_or_create_session(learner, session_id, *, force_new=False):
    if force_new:
        return ChatSession.objects.create(learner=learner, title="New study session")
    if session_id:
        return ChatSession.objects.filter(pk=session_id, learner=learner).first()
    latest = ChatSession.objects.filter(learner=learner).first()
    if latest:
        return latest
    return ChatSession.objects.create(learner=learner, title="Study session")


def _session_payload(session: ChatSession, *, include_messages=False) -> dict:
    msg_count = session.messages.count()
    last = session.messages.order_by("-created_at").first()
    data = {
        "id": session.id,
        "title": session.title or f"Session {session.id}",
        "message_count": msg_count,
        "preview": last.content[:120] if last else "",
        "updated_at": session.updated_at.isoformat(),
        "created_at": session.created_at.isoformat(),
    }
    if include_messages:
        data["messages"] = [
            {
                "role": m.role,
                "content": m.content,
                "sources": m.sources,
                "created_at": m.created_at.isoformat(),
            }
            for m in session.messages.all()
        ]
    return data


@api_view(["POST"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def chat(request):
    message = (request.data.get("message") or "").strip()
    if not message:
        return Response(
            {"detail": "message is required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    source_type = request.data.get("source_type") or None
    if source_type == "all":
        source_type = None

    try:
        top_k = min(int(request.data.get("top_k", getattr(settings, "RAG_TOP_K", 5))), 10)
    except (TypeError, ValueError):
        top_k = getattr(settings, "RAG_TOP_K", 5)

    learner = request.user
    session_id = request.data.get("session_id")
    force_new = bool(request.data.get("new_session"))
    session = _get_or_create_session(learner, session_id, force_new=force_new)

    with timed() as elapsed_ms:
        try:
            result = answer_question(
                message,
                source_type=source_type,
                top_k=top_k,
                learner=learner,
            )
        except (EmbeddingError, GenerationError) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    log_query(
        query=message,
        endpoint=QueryLog.Endpoint.CHAT,
        chunks=result.get("retrieval_chunks", []),
        source_type=source_type or "",
        top_k=top_k,
        grounded=result["grounded"],
        latency_ms=elapsed_ms(),
        learner=learner,
    )

    if session:
        if not session.messages.exists() or session.title in ("Study session", "New study session", ""):
            session.title = message[:80] + ("…" if len(message) > 80 else "")
        ChatMessage.objects.create(
            session=session,
            role=ChatMessage.Role.USER,
            content=message,
        )
        ChatMessage.objects.create(
            session=session,
            role=ChatMessage.Role.ASSISTANT,
            content=result["answer"],
            sources=result["sources"],
        )
        session.save(update_fields=["title", "updated_at"])

    return Response(
        {
            "answer": result["answer"],
            "sources": result["sources"],
            "grounded": result["grounded"],
            "intent": result.get("intent", "study"),
            "retrieved_count": result["retrieved_count"],
            "message": message,
            "session_id": session.id if session else None,
        }
    )


@api_view(["GET"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def chat_sessions(request):
    sessions = ChatSession.objects.filter(learner=request.user).order_by("-updated_at")[:30]
    return Response([_session_payload(s) for s in sessions])


@api_view(["GET"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def chat_session_detail(request, session_id: int):
    session = ChatSession.objects.filter(pk=session_id, learner=request.user).first()
    if not session:
        return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
    return Response(_session_payload(session, include_messages=True))


@api_view(["POST"])
@authentication_classes([LearnerTokenAuthentication])
@permission_classes([IsAuthenticated])
def chat_session_create(request):
    session = ChatSession.objects.create(learner=request.user, title="New study session")
    return Response(_session_payload(session), status=status.HTTP_201_CREATED)
