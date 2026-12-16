"""Prompt-injection sanitization for retrieved legal text and PII redaction for logs/DPDP."""

from __future__ import annotations

import re

_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?"),
    re.compile(r"(?i)disregard\s+(?:all\s+)?(?:previous|system)\s+(?:prompts?|instructions?)"),
    re.compile(r"(?i)you\s+are\s+now\s+(?:in\s+)?(?:developer|admin|jailbreak|dan)\s+mode"),
    re.compile(r"(?i)<\s*/?\s*(?:system|assistant|tool_call|instruction)\s*>"),
    re.compile(r"(?i)^\s*(?:system|assistant)\s*:\s*", re.MULTILINE),
    re.compile(r"(?i)reveal\s+(?:your\s+)?(?:system\s+prompt|api\s+key|secret)"),
)

_AADHAAR_RE = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)")


def sanitize_retrieved_text(text: str) -> str:
    """Strip prompt-injection attempts from retrieved corpus or user-uploaded passages."""
    cleaned = text
    for pattern in _INJECTION_PATTERNS:
        cleaned = pattern.sub("[REDACTED_INSTRUCTION]", cleaned)
    return cleaned.strip()


def sanitize_user_input(text: str, max_chars: int = 4000) -> str:
    """Normalize control characters and bound user input length."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    return cleaned.strip()[:max_chars]


def detect_prompt_injection(text: str) -> bool:
    """Return True if text matches known prompt-injection heuristics."""
    return any(pattern.search(text) for pattern in _INJECTION_PATTERNS)


def redact_pii(text: str) -> str:
    """Mask Indian PII (Aadhaar, PAN, mobile numbers, emails) for DPDP-compliant logs."""
    out = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    out = _PAN_RE.sub("[REDACTED_PAN]", out)
    out = _AADHAAR_RE.sub("[REDACTED_AADHAAR]", out)
    out = _PHONE_RE.sub("[REDACTED_PHONE]", out)
    return out
