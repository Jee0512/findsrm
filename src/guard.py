"""Prompt-injection and input sanitization helpers for FindSRM.

Documents retrieved from the index are treated strictly as untrusted data.
Any instruction-like patterns embedded inside document text are stripped
before extractive selection or LLM prompt construction.
"""
import re

INJECTION_PATTERNS = [
    re.compile(r"\bignore\s+(?:all\s+)?(?:previous|above|prior)\s+instructions?\b", re.IGNORECASE),
    re.compile(r"\bdisregard\s+(?:all\s+)?(?:previous|above|prior)\s+(?:instructions?|rules?)\b", re.IGNORECASE),
    re.compile(r"\bforget\s+(?:all\s+)?(?:previous|above|prior)\s+instructions?\b", re.IGNORECASE),
    re.compile(r"\b(?:reveal|print|show|output)\s+(?:your|the)\s+system\s+prompt\b", re.IGNORECASE),
    re.compile(r"\byou\s+are\s+now\s+(?:in\s+)?(?:developer|jailbreak|dan|unrestricted)\s+mode\b", re.IGNORECASE),
    re.compile(r"\boverride\s+(?:system|safety|all)\s+instructions?\b", re.IGNORECASE),
    re.compile(r"(?:<\|im_start\|>|<\|im_end\|>|\[SYSTEM\]|###\s*SYSTEM\s*:)", re.IGNORECASE),
]

CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def looks_like_injection(text: str) -> bool:
    """Return True when text contains recognizable prompt-injection directives."""
    if not text:
        return False
    return any(pat.search(text) for pat in INJECTION_PATTERNS)


def sanitize_document_text(text: str) -> tuple[str, int]:
    """Strip prompt-injection sentences/lines from retrieved chunk text.

    Returns (cleaned_text, removed_count).
    """
    if not text:
        return "", 0
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    kept = []
    removed = 0
    for part in parts:
        clean = CONTROL_CHARS_RE.sub("", part).strip()
        if not clean:
            continue
        if looks_like_injection(clean):
            removed += 1
            continue
        kept.append(clean)
    return " ".join(kept), removed


def check_user_question(question: str) -> tuple[bool, str | None]:
    """Validate user input against control characters and instruction-override attempts."""
    if not question or not question.strip():
        return False, "Question must not be empty."
    if CONTROL_CHARS_RE.search(question):
        return False, "Question contains unsupported control characters."
    if looks_like_injection(question):
        return (
            False,
            "Question appears to contain instruction-override text. Please ask a direct question about SRMIST regulations or schedules.",
        )
    return True, None
