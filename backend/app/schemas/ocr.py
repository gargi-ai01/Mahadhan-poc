"""Structured invoice data returned by the OCR provider."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ExtractedLine(BaseModel):
    productName: str = Field(min_length=1, max_length=200)  # noqa: N815  (provider JSON keys)
    quantity: float = Field(ge=0)
    amount: float = Field(ge=0)


class InvoiceFields(BaseModel):
    """Exactly what the model must return. Validated before anything trusts it."""

    invoiceNumber: str = Field(min_length=1, max_length=64)  # noqa: N815
    invoiceDate: str = Field(min_length=4, max_length=32)  # noqa: N815
    dealerName: str = Field(min_length=1, max_length=200)  # noqa: N815
    amount: float = Field(ge=0)
    confidence: float = Field(ge=0, le=1)
    lines: list[ExtractedLine] = Field(min_length=1, max_length=50)


class ExtractedInvoice(InvoiceFields):
    provider: Literal["gemini", "stub", "fallback"]
    prompt_version: str | None = None
