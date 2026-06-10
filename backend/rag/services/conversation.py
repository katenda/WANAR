from .knowledge_base import get_knowledge_base


def _doc_summary(kb: dict) -> str:
    if not kb["documents"]:
        return ""
    lines = [
        f"  • {d.get('source_type_label') or d['title']} ({d['chunk_count']} sections, {d['page_count']} pages)"
        for d in kb["documents"]
    ]
    return "\n".join(lines)


def respond_greeting(learner=None) -> str:
    kb = get_knowledge_base()
    name = ""
    progress_line = ""
    if learner:
        name = learner.display_name or "there"
        if learner.active_module:
            progress_line = (
                f"\nYour current lesson is \"{learner.active_module.title}\". "
                "I'll guide you step by step — ask me anything from this lesson, "
                "or tap a suggested question in the study path panel.\n"
            )

    if not kb["ready"]:
        return (
            f"Hello{f' {name}' if name else ''}! I'm WANAR Practice, your Washington State caregiver certification tutor.\n\n"
            "The knowledge base is empty right now. An instructor needs to ingest the DSHS PDFs first.\n\n"
            "Once ready, I'll walk you through every lesson on your study path."
        )

    docs = _doc_summary(kb)
    return (
        f"Hello{f' {name}' if name else ''}! I'm your personal tutor for Washington State NAR and caregiver training.\n\n"
        f"I'll guide you through {kb['document_count']} official curriculum books ({kb['chunk_count']} sections):\n"
        f"{docs}\n"
        f"{progress_line}\n"
        "Your study path on the left shows each lesson — work through them in order, or ask me anything.\n\n"
        "Try:\n"
        "  • What is person-centered care?\n"
        "  • What are signs of depression?\n"
        "  • What is sundowning?\n\n"
        "Say \"help\" anytime."
    )


def respond_help(learner=None) -> str:
    kb = get_knowledge_base()
    caps = "\n".join(f"  • {c}" for c in kb["capabilities"])
    topics = "\n".join(f"  • {t}" for t in kb["topics"][:6])

    status = (
        f"Ready — {kb['vector_count']} vectors indexed."
        if kb["ready"]
        else "Not ready — ingest documents first."
    )

    docs = _doc_summary(kb) or "  (no documents ingested yet)"

    lesson_line = ""
    if learner and learner.active_module:
        lesson_line = f"\n\nCurrent lesson: {learner.active_module.title}"

    return (
        "WANAR Practice — Your Study Guide\n\n"
        f"Status: {status}\n\n"
        "Documents:\n"
        f"{docs}\n\n"
        "I can help with:\n"
        f"{caps}\n\n"
        "Example topics in the curriculum:\n"
        f"{topics}\n\n"
        "Follow your study path lesson by lesson, mark lessons complete when ready, "
        f"and ask me questions anytime.{lesson_line}"
    )


def respond_thanks(learner=None) -> str:
    return (
        "You're welcome! Good luck with your NAR studies. "
        "Ask another question whenever you're ready."
    )


def respond_goodbye(learner=None) -> str:
    return "Goodbye! Come back anytime you want to review the curriculum. You've got this!"


def respond_conversational(intent: str, *, learner=None) -> str:
    handlers = {
        "greeting": respond_greeting,
        "help": respond_help,
        "thanks": respond_thanks,
        "goodbye": respond_goodbye,
    }
    return handlers[intent](learner=learner)
