import re

# Common repeated headers/footers in DSHS curriculum PDFs
_NOISE_PATTERNS = [
    re.compile(r"^Fundamentals of Caregiving.*$", re.I | re.M),
    re.compile(r"^Mental Health, Level 1.*$", re.I | re.M),
    re.compile(r"^for Individual Providers\s*$", re.I | re.M),
    re.compile(r"^Aging and Long-Term Support Administration\s*$", re.I | re.M),
    re.compile(r"^sredivorP laudividnI rof\s*$", re.I | re.M),
    re.compile(r"^\d+\s*$", re.M),  # lone page numbers
]


def sanitize_text(text: str) -> str:
    """Remove characters PostgreSQL text fields reject."""
    return text.replace("\x00", "")


def clean_page_text(text: str) -> str:
    """Normalize extracted PDF text."""
    if not text:
        return ""

    text = sanitize_text(text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"-\n(\w)", r"\1", text)  # de-hyphenate line breaks
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    for pattern in _NOISE_PATTERNS:
        text = pattern.sub("", text)

    return text.strip()


def guess_section_title(text: str) -> str:
    """Pick a short heading from the start of a chunk if present."""
    for line in text.split("\n")[:8]:
        line = line.strip()
        if not line or len(line) > 120:
            continue
        if line.endswith(".") and len(line.split()) > 8:
            continue
        if re.match(r"^(unit|chapter|section|module)\s+\d+", line, re.I):
            return line[:512]
        if line.isupper() and len(line) > 4:
            return line[:512]
        if re.match(r"^\d+(\.\d+)*\s+\S", line):
            return line[:512]
    return ""
