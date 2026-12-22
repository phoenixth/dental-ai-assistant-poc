"""PDPA PII detection and redaction before any external LLM call."""

import re
from dataclasses import dataclass

# Thai 13-digit National ID (with optional dashes or spaces)
_THAI_ID_RE = re.compile(r"(?<!\d)\d{1}[-\s]?\d{4}[-\s]?\d{5}[-\s]?\d{2}[-\s]?\d{1}(?!\d)")

# Thai mobile (06/08/09) and landline (02) or +66 format
_THAI_PHONE_RE = re.compile(
    r"(?<!\d)(?:\+66[-\s]?\d{1,2}[-\s]?\d{3,4}[-\s]?\d{4}|0[689]\d[-\s]?\d{3}[-\s]?\d{4}|02[-\s]?\d{3}[-\s]?\d{4})(?!\d)"
)

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

_LINE_ID_RE = re.compile(
    r"(?i)\b(?:line\s*(?:id)?|ไลน์(?:\s*ไอดี)?)\s*[:：]?\s*@?[a-z0-9._-]{3,30}"
)


@dataclass(frozen=True)
class RedactionResult:
    """Result of PII redaction without retaining raw PII values."""

    redacted_text: str
    masked_types: list[str]
    redaction_count: int


def redact_pii(text: str) -> RedactionResult:
    """Mask Thai National IDs, phone numbers, emails, and LINE IDs.

    Returns sanitized text and a list of masked PII category names.
    """
    masked_types: list[str] = []
    count = 0
    sanitized = text

    patterns: list[tuple[str, re.Pattern[str], str]] = [
        ("THAI_NATIONAL_ID", _THAI_ID_RE, "[REDACTED_THAI_ID]"),
        ("PHONE_NUMBER", _THAI_PHONE_RE, "[REDACTED_PHONE]"),
        ("EMAIL", _EMAIL_RE, "[REDACTED_EMAIL]"),
        ("LINE_ID", _LINE_ID_RE, "[REDACTED_LINE_ID]"),
    ]

    for label, pattern, replacement in patterns:
        sanitized, n = pattern.subn(replacement, sanitized)
        if n > 0:
            masked_types.append(label)
            count += n

    return RedactionResult(
        redacted_text=sanitized,
        masked_types=masked_types,
        redaction_count=count,
    )
