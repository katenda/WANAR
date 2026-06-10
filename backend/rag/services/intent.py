import re

GREETING_RE = re.compile(
    r"^(hi|hello|hey|howdy|good\s+(morning|afternoon|evening)|what'?s\s+up|yo)"
    r"(\s|!|\?|\.|,|$)",
    re.I,
)
THANKS_RE = re.compile(r"^(thanks|thank\s+you|thx|ty)(\s|!|\?|\.|$)", re.I)
GOODBYE_RE = re.compile(r"^(bye|goodbye|see\s+you|good\s+night)(\s|!|\?|\.|$)", re.I)
HELP_RE = re.compile(
    r"^(help|\?)$|what\s+can\s+you\s+(do|help)|what\s+do\s+you\s+know|"
    r"what\s+is\s+this|who\s+are\s+you|knowledge\s+base",
    re.I,
)


def detect_intent(message: str) -> str:
    """
    Route message before RAG.
    Returns: greeting | thanks | goodbye | help | study
    """
    text = message.strip()
    if not text:
        return "study"

    lower = text.lower()

    if THANKS_RE.match(lower):
        return "thanks"
    if GOODBYE_RE.match(lower) and len(lower) < 50:
        return "goodbye"
    if HELP_RE.search(lower) and len(lower) < 120:
        return "help"
    if GREETING_RE.match(lower) and len(lower) < 60:
        return "greeting"
    # Short casual openers: "hi there", "hello!"
    if len(lower) < 25 and lower.split()[0] in {"hi", "hello", "hey", "howdy"}:
        return "greeting"

    return "study"
