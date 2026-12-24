"""
Module: app.core.wording
Purpose: Keep technology names out of text that admins read.
"""
from __future__ import annotations

import re

# Older claims and audit events were saved with these words. The records stay as
# they are; only what is shown or exported changes.
_REPLACEMENTS = (
    (re.compile(r"\bprovider=\w+;?\s*"), ""),
    (re.compile(r"\s*\(OCR fallback\)"), ""),
    (re.compile(r"\bOCR service could not read the image\."), "The bill could not be read automatically."),
    (re.compile(r"\b(?:AI|OCR) confidence\b"), "Reading confidence"),
)


def plain_text(value: str | None) -> str:
    text = value or ""
    for pattern, replacement in _REPLACEMENTS:
        text = pattern.sub(replacement, text)
    return text
