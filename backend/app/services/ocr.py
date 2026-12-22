"""
Module: app.services.ocr
Purpose: Read invoice fields with Gemini when configured, otherwise with a
deterministic stub for local demos.
"""
from __future__ import annotations

import base64
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError

from app.clients.gemini import GeminiClient
from app.core.errors import OutputParseError, UpstreamError
from app.prompts import invoice_extraction
from app.schemas.ocr import ExtractedInvoice, InvoiceFields

logger = logging.getLogger(__name__)

# Fallback reads are capped below any sane approval threshold so they always
# reach a human.
FALLBACK_MAX_CONFIDENCE = 0.45

_STUB_CATALOG = [
    {"productName": "Mahadhan Urea 45kg", "quantity": 4, "amount": 2400},
    {"productName": "Mahadhan DAP 50kg", "quantity": 2, "amount": 2800},
    {"productName": "Mahadhan NPK 50kg", "quantity": 3, "amount": 4500},
]


def _hash_seed(value: str) -> int:
    seed = 0
    for char in value:
        seed = (seed * 31 + ord(char)) & 0xFFFFFFFF
    return seed


def stub_extract(*, file_name: str, file_size: int) -> ExtractedInvoice:
    """Demo reader. The file name steers the outcome: 'reject'/'invalid' gives a
    non-eligible product, 'review'/'blurry' gives low confidence."""
    seed = _hash_seed(f"{file_name}:{file_size}")
    lower = file_name.lower()
    base: dict[str, Any] = {
        "invoiceNumber": f"INV-{seed % 1_000_000:06d}",
        "invoiceDate": datetime.now(timezone.utc).date().isoformat(),
        "provider": "stub",
    }
    if any(tag in lower for tag in ("blank", "unreadable", "unvisible", "invisible")):
        if "blank" in lower:
            unreadable_reason = "Image is blank."
        elif "unvisible" in lower or "invisible" in lower:
            unreadable_reason = "Text is not visible."
        else:
            unreadable_reason = "Invoice is unreadable."
        return ExtractedInvoice.model_validate(
            {
                "readable": False,
                "unreadableReason": unreadable_reason,
                "invoiceNumber": "",
                "invoiceDate": "",
                "dealerName": "",
                "amount": 0,
                "confidence": 0.15,
                "lines": [],
                "provider": "stub",
            }
        )
    if "reject" in lower or "invalid" in lower:
        line = {"productName": "Generic Fertilizer Mix", "quantity": 2, "amount": 500}
        fields = {"dealerName": "Unknown Dealer", "confidence": 0.90}
    elif "review" in lower or "blurry" in lower:
        line = {"productName": "Mahadhan NPK 50kg", "quantity": 2, "amount": 3200}
        fields = {"dealerName": "Shree Agro Agency", "confidence": 0.55}
    else:
        line = _STUB_CATALOG[seed % len(_STUB_CATALOG)]
        fields = {
            "dealerName": "Mahadhan Authorised Dealer",
            "confidence": 0.88 + (seed % 10) / 100,
        }
    return ExtractedInvoice.model_validate(
        {**base, **fields, "amount": line["amount"], "lines": [line]}
    )


def _parse_fields(raw: str) -> InvoiceFields:
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw, flags=re.IGNORECASE)
    candidate = fenced.group(1).strip() if fenced else raw.strip()
    start, end = candidate.find("{"), candidate.rfind("}")
    if start < 0 or end <= start:
        raise OutputParseError(detail="OCR reply contained no JSON object")
    try:
        return InvoiceFields.model_validate(json.loads(candidate[start : end + 1]))
    except (json.JSONDecodeError, ValidationError) as error:
        raise OutputParseError(detail=str(error)[:500]) from error


def gemini_extract(
    client: GeminiClient, *, mime_type: str, data: bytes, repair_retries: int
) -> ExtractedInvoice:
    contents: list[dict[str, Any]] = [
        {
            "role": "user",
            "parts": [
                {"text": invoice_extraction.build_user_request()},
                {
                    "inline_data": {
                        "mime_type": mime_type,
                        "data": base64.b64encode(data).decode("ascii"),
                    }
                },
            ],
        }
    ]
    system = invoice_extraction.build_system_instruction()
    for attempt in range(repair_retries + 1):
        reply = client.generate_json(system_instruction=system, contents=contents)
        try:
            fields = _parse_fields(reply.text)
        except OutputParseError as error:
            # The raw reply can carry the farmer's name or phone from the bill, so it
            # is kept to DEBUG (off by default); WARNING gets metadata only.
            logger.warning(
                "Unparseable OCR output (attempt %d, %d chars): %s",
                attempt + 1, len(reply.text), error.detail,
            )
            logger.debug("Raw OCR output: %r", reply.text[:2000])
            if attempt == repair_retries:
                raise
            contents.append({"role": "model", "parts": [{"text": reply.text}]})
            contents.append(
                {
                    "role": "user",
                    "parts": [{"text": invoice_extraction.build_repair_request(error.detail or "")}],
                }
            )
            continue
        return ExtractedInvoice(
            **fields.model_dump(),
            provider="gemini",
            prompt_version=invoice_extraction.PROMPT_VERSION,
        )
    raise OutputParseError(detail="OCR repair retries exhausted")  # unreachable


def extract_invoice(
    *,
    client: GeminiClient | None,
    file_name: str,
    mime_type: str,
    data: bytes,
    repair_retries: int,
) -> ExtractedInvoice:
    if client is None:
        return stub_extract(file_name=file_name, file_size=len(data))
    try:
        return gemini_extract(
            client, mime_type=mime_type, data=data, repair_retries=repair_retries
        )
    except (UpstreamError, OutputParseError):
        # shortcut: the fallback routes unreadable/failed reads to manual review so
        # admins can inspect the image itself instead of failing the farmer's upload.
        logger.warning("Gemini extraction failed; using fallback for manual review", exc_info=True)
        return ExtractedInvoice(
            readable=False,
            unreadableReason="OCR service could not read the image.",
            invoiceNumber="",
            invoiceDate="",
            dealerName="Unreadable (OCR fallback)",
            amount=0,
            confidence=min(0.25, FALLBACK_MAX_CONFIDENCE),
            lines=[],
            provider="fallback",
            prompt_version=invoice_extraction.PROMPT_VERSION,
        )
