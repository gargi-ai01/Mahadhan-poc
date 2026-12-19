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
from app.services.storage import upload_url

templates = Jinja2Templates(directory=str(get_settings().frontend_dir / "templates"))

_BADGES = {
    "CREDITED": "badge badge-success",
    "APPROVED": "badge badge-success",
    "MANUAL_REVIEW": "badge badge-warning",
    "REJECTED": "badge badge-danger",
    "CREDIT_FAILED": "badge badge-danger",
}


def status_badge(status: str) -> str:
    return _BADGES.get(status, "badge badge-neutral")


def status_label(status: str) -> str:
    return status.replace("_", " ")


def format_inr(amount: float | None) -> str:
    return "—" if amount is None else f"₹{amount:,.0f}"


def format_datetime(value: datetime | None) -> str:
    return "—" if value is None else to_ist(value).strftime("%d/%m/%Y, %I:%M %p IST")


def ocr_provider(extracted_json: str | None) -> str:
    if not extracted_json:
        return ""
    try:
        provider = json.loads(extracted_json).get("provider")
    except (json.JSONDecodeError, AttributeError):
        return ""
    return f" · OCR {provider}" if provider else ""


templates.env.filters.update(
    status_badge=status_badge,
    status_label=status_label,
    inr=format_inr,
    dt=format_datetime,
    ocr_provider=ocr_provider,
    upload_url=upload_url,
)


def render(
    request: Request, name: str, context: dict[str, Any] | None = None, status_code: int = 200
) -> Response:
    return templates.TemplateResponse(request, name, context or {}, status_code=status_code)
