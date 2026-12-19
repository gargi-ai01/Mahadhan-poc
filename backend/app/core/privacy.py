"""
Module: app.core.privacy
Purpose: Mobile number normalisation and masking for logs.
"""
from __future__ import annotations

import re

_INDIAN_MOBILE = re.compile(r"^[6-9]\d{9}$")


def normalize_mobile(mobile: str) -> str:
    """Keep the last 10 digits, dropping +91, spaces and punctuation."""
    return re.sub(r"\D", "", mobile)[-10:]


def is_valid_indian_mobile(mobile: str) -> bool:
    return bool(_INDIAN_MOBILE.match(normalize_mobile(mobile)))


def mask_mobile(mobile: str) -> str:
    """Log-safe form: only the last four digits."""
    digits = normalize_mobile(mobile)
    return f"******{digits[-4:]}" if digits else "none"
