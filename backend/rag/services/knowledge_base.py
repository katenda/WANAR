"""Knowledge base metadata — what the assistant can search."""

from rag.models import Chunk, Document
from rag.services.chroma_store import collection_count
from rag.services.documents import document_payload

SAMPLE_QUESTIONS = {
    "fundamentals": [
        "What is person-centered care?",
        "How should a caregiver assist with bathing?",
        "What are standard precautions for infection control?",
    ],
    "mental_health": [
        "What are signs of depression in elderly residents?",
        "How do you communicate with someone experiencing psychosis?",
        "What is bipolar disorder?",
    ],
    "dementia": [
        "What is dementia and how does it progress?",
        "How do you respond to challenging dementia-related behaviors?",
        "What is sundowning?",
    ],
}


def get_knowledge_base() -> dict:
    documents = Document.objects.all().order_by("title")
    doc_list = []
    for doc in documents:
        payload = document_payload(doc)
        payload["sample_questions"] = SAMPLE_QUESTIONS.get(doc.source_type, [])
        doc_list.append(payload)

    topics = [
        "Person-centered care and client rights",
        "Activities of daily living (bathing, eating, mobility)",
        "Infection control and safety",
        "Mental health (depression, anxiety, bipolar, psychosis)",
        "Dementia (stages, behaviors, communication, sundowning)",
        "Documentation and the care team",
        "Professional boundaries and cultural competence",
    ]

    filters = [{"value": "all", "label": "All books"}] + [
        {"value": doc["source_type"], "label": doc["source_type_label"]}
        for doc in doc_list
        if doc["source_type"] != "other"
    ]

    return {
        "name": "WANAR Practice Knowledge Base",
        "description": (
            "Washington State DSHS caregiver training curriculum for NAR/CNA exam preparation. "
            "Three specialty tracks: Fundamentals, Mental Health, and Dementia."
        ),
        "ready": bool(documents) and collection_count() > 0,
        "document_count": len(doc_list),
        "chunk_count": Chunk.objects.count(),
        "vector_count": collection_count(),
        "documents": doc_list,
        "filters": filters,
        "topics": topics,
        "capabilities": [
            "Answer study questions from official DSHS curriculum",
            "Cite document name and page numbers",
            "Filter by book (Fundamentals, Mental Health, or Dementia)",
            "Download official curriculum PDFs for offline study",
            "Conversational help — say hi or ask for help anytime",
        ],
    }
