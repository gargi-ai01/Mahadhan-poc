from __future__ import annotations

import base64
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Literal, TypedDict
from urllib.parse import quote

import httpx
from pydantic import BaseModel, Field, ValidationError

from app.config import get_settings

logger = logging.getLogger("mahadhan.ocr")


class ExtractedLine(TypedDict):
    productName: str
    quantity: float
    amount: float


class ExtractedInvoice(TypedDict):
    invoiceNumber: str
    invoiceDate: str
    dealerName: str
    amount: float
    confidence: float
    lines: list[ExtractedLine]
    provider: Literal["gemini", "stub"]


class _LineModel(BaseModel):
    productName: str = Field(min_length=1)
    quantity: float = Field(ge=0)
    amount: float = Field(ge=0)


class _InvoiceModel(BaseModel):
    invoiceNumber: str = Field(min_length=1)
    invoiceDate: str = Field(min_length=4)
    dealerName: str = Field(min_length=1)
    amount: float = Field(ge=0)
    confidence: float = Field(ge=0, le=1)
    lines: list[_LineModel] = Field(min_length=1)


def hash_seed(value: str) -> int:
    hash_value = 0
    for char in value:
        hash_value = (hash_value * 31 + ord(char)) & 0xFFFFFFFF
    return hash_value


def stub_extract(*, file_name: str, file_size: int) -> ExtractedInvoice:
    seed = hash_seed(f"{file_name}:{file_size}")
    invoice_number = f"INV-{seed % 1000000:06d}"
    lower = file_name.lower()
    today = datetime.now(timezone.utc).date().isoformat()

    if "reject" in lower or "invalid" in lower:
        return {
            "invoiceNumber": invoice_number,
            "invoiceDate": today,
            "dealerName": "Unknown Dealer",
            "amount": 500,
            "confidence": 0.42,
            "provider": "stub",
            "lines": [
                {"productName": "Generic Fertilizer Mix", "quantity": 2, "amount": 500}
            ],
        }

    if "review" in lower or "blurry" in lower:
        return {
            "invoiceNumber": invoice_number,
            "invoiceDate": today,
            "dealerName": "Shree Agro Agency",
            "amount": 3200,
            "confidence": 0.55,
            "provider": "stub",
            "lines": [{"productName": "Mahadhan NPK 50kg", "quantity": 2, "amount": 3200}],
        }

    catalog = [
        {"productName": "Mahadhan Urea 45kg", "quantity": 4, "amount": 2400},
        {"productName": "Mahadhan DAP 50kg", "quantity": 2, "amount": 2800},
        {"productName": "Mahadhan NPK 50kg", "quantity": 3, "amount": 4500},
    ]
    pick = catalog[seed % len(catalog)]
    return {
        "invoiceNumber": invoice_number,
        "invoiceDate": today,
        "dealerName": "Mahadhan Authorised Dealer",
        "amount": pick["amount"],
        "confidence": 0.88 + (seed % 10) / 100,
        "provider": "stub",
        "lines": [
            {
                "productName": pick["productName"],
                "quantity": pick["quantity"],
                "amount": pick["amount"],
            }
        ],
    }


def _extract_json_object(text: str) -> Any:
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, flags=re.IGNORECASE)
    candidate = fenced.group(1).strip() if fenced else text.strip()
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("OCR response did not contain JSON.")
    return json.loads(candidate[start : end + 1])


def resolve_mime_type(file_name: str, mime_type: str | None = None) -> str:
    if mime_type and mime_type != "application/octet-stream":
        return mime_type
    lower = file_name.lower()
    if lower.endswith(".png"):
        return "image/png"
    if lower.endswith(".webp"):
        return "image/webp"
    if lower.endswith(".gif"):
        return "image/gif"
    if lower.endswith(".pdf"):
        return "application/pdf"
    return "image/jpeg"


async def gemini_extract(
    *, file_name: str, mime_type: str, data: bytes
) -> ExtractedInvoice:
    settings = get_settings()
    mime = resolve_mime_type(file_name, mime_type)
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{quote(settings.gemini_model, safe='')}:generateContent"
        f"?key={quote(settings.gemini_api_key, safe='')}"
    )
    prompt = (
        "Extract fertilizer purchase invoice fields for Mahadhan / Deepak Fertilisers. "
        "Return ONLY JSON with keys: invoiceNumber, invoiceDate (YYYY-MM-DD if possible), "
        "dealerName, amount (number), confidence (0-1), lines (array of {productName, quantity, amount}). "
        "Prefer product names as printed. Include purchase lines only. "
        "If a field is unreadable, still return best effort and lower confidence."
    )
    body = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt},
                    {
                        "inline_data": {
                            "mime_type": mime,
                            "data": base64.b64encode(data).decode("ascii"),
                        }
                    },
                ],
            }
        ],
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(url, json=body)

    if response.status_code >= 400:
        raise RuntimeError(
            f"Gemini OCR failed ({response.status_code}): {response.text[:300]}"
        )

    payload = response.json()
    parts = (
        payload.get("candidates", [{}])[0]
        .get("content", {})
        .get("parts", [])
    )
    content = "\n".join(part.get("text") or "" for part in parts).strip()
    if not content:
        raise RuntimeError("Gemini OCR returned an empty response.")

    parsed = _InvoiceModel.model_validate(_extract_json_object(content))
    return {
        "invoiceNumber": parsed.invoiceNumber,
        "invoiceDate": parsed.invoiceDate,
        "dealerName": parsed.dealerName,
        "amount": parsed.amount,
        "confidence": parsed.confidence,
        "lines": [
            {
                "productName": line.productName,
                "quantity": line.quantity,
                "amount": line.amount,
            }
            for line in parsed.lines
        ],
        "provider": "gemini",
    }


async def extract_invoice_from_file(
    *,
    file_name: str,
    file_size: int,
    mime_type: str | None = None,
    data: bytes | None = None,
) -> ExtractedInvoice:
    settings = get_settings()
    if settings.gemini_api_key and data:
        try:
            return await gemini_extract(
                file_name=file_name,
                mime_type=mime_type or "image/jpeg",
                data=data,
            )
        except (ValidationError, Exception) as error:  # noqa: BLE001
            logger.error("Gemini extraction failed, using stub: %s", error)
            stub = stub_extract(file_name=file_name, file_size=file_size)
            stub["confidence"] = min(stub["confidence"], 0.45)
            stub["dealerName"] = f"{stub['dealerName']} (OCR fallback)"
            return stub

    return stub_extract(file_name=file_name, file_size=file_size)
