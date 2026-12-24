"""
Module: app.core.templating
Purpose: Jinja environment for the server-rendered pages in frontend/templates.
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from fastapi import Request
from fastapi.templating import Jinja2Templates
from starlette.responses import Response

from app.core.clock import to_ist
from app.core.config import get_settings
from app.core.i18n import LANGUAGES, Translator, language_of
from app.core.wording import plain_text
from app.services.storage import upload_url

templates = Jinja2Templates(directory=str(get_settings().frontend_dir / "templates"))

# Each status has a word and a shape (see .status-* in styles.css), so state is
# never carried by colour alone.
_STATUS_LABELS = {
    "SUBMITTED": "Submitted",
    "MANUAL_REVIEW": "Needs review",
    "APPROVED": "Approved",
    "CREDITED": "Credited",
    "CREDIT_FAILED": "Credit failed",
    "REJECTED": "Rejected",
}


def status_class(status: str) -> str:
    return f"status status-{status.lower().replace('_', '-')}"


def status_label(status: str) -> str:
    return _STATUS_LABELS.get(status, status.replace("_", " ").capitalize())


_CHANNEL_LABELS = {"whatsapp": "WhatsApp", "qr": "QR code", "influencer": "Influencer", "direct": "Direct"}


def channel_label(channel: str) -> str:
    return _CHANNEL_LABELS.get(channel, channel.capitalize())


def is_image(mime_type: str | None) -> bool:
    return bool(mime_type and mime_type.startswith("image/"))


def format_inr(amount: float | None) -> str:
    return "—" if amount is None else f"₹{amount:,.0f}"


def format_datetime(value: datetime | None) -> str:
    return "—" if value is None else to_ist(value).strftime("%d/%m/%Y, %I:%M %p IST")


def ocr_provider(extracted_json: str | None) -> str:
    """'gemini', 'stub' or 'fallback'; empty when unknown."""
    if not extracted_json:
        return ""
    try:
        provider = json.loads(extracted_json).get("provider")
    except (json.JSONDecodeError, AttributeError):
        return ""
    return str(provider or "")


templates.env.filters.update(
    status_class=status_class,
    status_label=status_label,
    is_image=is_image,
    channel_label=channel_label,
    inr=format_inr,
    dt=format_datetime,
    ocr_provider=ocr_provider,
    plain=plain_text,
    upload_url=upload_url,
)


def render_farmer(request: Request, name: str, context: dict[str, Any] | None = None) -> Response:
    """A farmer page in the language they chose."""
    here = request.url.path + (f"?{request.url.query}" if request.url.query else "")
    return render(
        request, name,
        {
            **(context or {}),
            "t": Translator(language_of(request)),
            "languages": LANGUAGES,
            "here": here,
            "review_days": get_settings().review_days,
        },
    )


def render(
    request: Request, name: str, context: dict[str, Any] | None = None, status_code: int = 200
) -> Response:
    return templates.TemplateResponse(request, name, context or {}, status_code=status_code)
