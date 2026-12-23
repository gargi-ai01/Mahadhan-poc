"""
Module: app.core.i18n
Purpose: Farmer page text in English, Marathi and Hindi (frontend/i18n/*.json).
"""
from __future__ import annotations

import json
from functools import lru_cache
from urllib.parse import urlsplit

from fastapi import Request
from markupsafe import Markup

from app.core.config import get_settings

DEFAULT_LANGUAGE = "en"
LANGUAGES = {"en": "English", "mr": "मराठी", "hi": "हिन्दी"}
LANGUAGE_COOKIE = "lang"
LANGUAGE_COOKIE_SECONDS = 365 * 24 * 3600
# Set for the one redirect after a language switch, so it is not counted as a link open.
SWITCHED_COOKIE = "lang_switched"
_LOCALIZED_PATHS = {"/", "/claim", "/status"}


@lru_cache
def messages(language: str) -> dict[str, str]:
    path = get_settings().frontend_dir / "i18n" / f"{language}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def language_of(request: Request) -> str:
    chosen = request.cookies.get(LANGUAGE_COOKIE, "")
    return chosen if chosen in LANGUAGES else DEFAULT_LANGUAGE


def safe_farmer_path(target: str) -> str:
    """Only our own farmer pages, so the switcher cannot redirect elsewhere."""
    parts = urlsplit(target)
    if parts.scheme or parts.netloc or parts.path not in _LOCALIZED_PATHS:
        return "/"
    return f"{parts.path}?{parts.query}" if parts.query else parts.path


class Translator:
    """t("key", name=value). Values are escaped; `html` is for our own markup in the files."""

    def __init__(self, language: str) -> None:
        self.language = language
        self.messages = messages(language)

    def __call__(self, key: str, **values: object) -> str:
        text = self.messages[key]
        for name, value in values.items():
            text = text.replace(f"{{{name}}}", str(value))
        return text

    def html(self, key: str) -> Markup:
        return Markup(self.messages[key])
