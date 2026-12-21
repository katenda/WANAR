from django.conf import settings

from accounts.services.learning import get_tutor_context

from .conversation import respond_conversational
from .generation import format_sources, generate_answer
from .grounding import is_grounded
from .intent import detect_intent
from .retrieval import retrieve


def answer_question(
    question: str,
    *,
    source_type: str | None = None,
    top_k: int | None = None,
    learner=None,
) -> dict:
    """Answer one chat turn.

    Non-study intents (greeting, help) skip retrieval. Study questions retrieve
    chunks, refuse to invent an answer when nothing is grounded, and otherwise
    generate from the numbered curriculum context. The learner's current module
    is added to the system prompt when a learner is signed in.
    """
    intent = detect_intent(question)

    tutor_context = get_tutor_context(learner) if learner else ""

    if intent != "study":
        return {
            "answer": respond_conversational(intent, learner=learner),
            "sources": [],
            "grounded": True,
            "intent": intent,
            "retrieved_count": 0,
            "retrieval_chunks": [],
        }

    top_k = top_k or getattr(settings, "RAG_TOP_K", 5)
    min_score = getattr(settings, "RAG_MIN_SCORE", 0.35)

    chunks = retrieve(
        question,
        top_k=top_k,
        source_type=source_type,
        min_score=min_score,
    )

    grounded = is_grounded(chunks)

    if not grounded:
        answer = generate_answer(
            question,
            [],
            no_context=True,
            tutor_context=tutor_context,
        )
        return {
            "answer": answer,
            "sources": [],
            "grounded": False,
            "intent": "study",
            "retrieved_count": len(chunks),
            "retrieval_chunks": chunks,
        }

    answer = generate_answer(question, chunks, tutor_context=tutor_context)
    return {
        "answer": answer,
        "sources": format_sources(chunks),
        "grounded": True,
        "intent": "study",
        "retrieved_count": len(chunks),
        "retrieval_chunks": chunks,
    }
