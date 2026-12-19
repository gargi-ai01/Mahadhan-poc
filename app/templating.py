import json
from datetime import datetime
from typing import Any

from fastapi.templating import Jinja2Templates
from starlette.responses import Response

from app.config import ROOT_DIR
from app.services.status import status_badge_class, status_label

templates = Jinja2Templates(directory=str(ROOT_DIR / "templates"))
templates.env.filters["status_badge"] = status_badge_class
templates.env.filters["status_label"] = status_label


def format_inr(amount: float | None) -> str:
    if amount is None:
        return "—"
    return f"₹{amount:,.0f}"


def format_datetime(value: datetime | None) -> str:
    if value is None:
        return "—"
    return value.strftime("%d/%m/%Y, %I:%M:%S %p")


def ocr_provider(extracted_json: str | None) -> str:
    if not extracted_json:
        return ""
    try:
        parsed = json.loads(extracted_json)
        provider = parsed.get("provider")
        return f" · OCR {provider}" if provider else ""
    except json.JSONDecodeError:
        return ""


templates.env.filters["inr"] = format_inr
templates.env.filters["dt"] = format_datetime
templates.env.filters["ocr_provider"] = ocr_provider


def render(
    request,
    name: str,
    context: dict[str, Any] | None = None,
    status_code: int = 200,
) -> Response:
    payload = {"request": request, **(context or {})}
    return templates.TemplateResponse(
        request, name, payload, status_code=status_code
    )
