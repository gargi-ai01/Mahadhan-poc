"""Structured invoice data returned by the OCR provider."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

UNREADABLE_MAX_CONFIDENCE = 0.25


class ExtractedLine(BaseModel):
    productName: str = Field(min_length=1, max_length=200)  # noqa: N815  (provider JSON keys)
    quantity: float = Field(ge=0)
    amount: float = Field(ge=0)


class InvoiceFields(BaseModel):
    """Exactly what the model must return. Validated before anything trusts it."""

    readable: bool = True
    unreadableReason: str = Field(default="", max_length=200)  # noqa: N815
    invoiceNumber: str = Field(default="", max_length=64)  # noqa: N815
    invoiceDate: str = Field(default="", max_length=32)  # noqa: N815
    dealerName: str = Field(default="", max_length=200)  # noqa: N815
    amount: float = Field(default=0, ge=0)
    taxAmount: float = Field(default=0, ge=0)  # noqa: N815
    discountAmount: float = Field(default=0, ge=0)  # noqa: N815
    confidence: float = Field(ge=0, le=1)
    lines: list[ExtractedLine] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def _validate_readability(self) -> InvoiceFields:
        if not self.readable:
            # Cap confidence low so blank/blurry/unreadable invoices never auto-approve.
            self.confidence = min(self.confidence, UNREADABLE_MAX_CONFIDENCE)
            return self
        if not self.invoiceNumber.strip():
            raise ValueError("invoiceNumber is required when readable is true")
        if len(self.invoiceDate.strip()) < 4:
            raise ValueError("invoiceDate must be at least 4 characters when readable is true")
        if not self.dealerName.strip():
            raise ValueError("dealerName is required when readable is true")
        if not self.lines:
            raise ValueError("lines must contain at least 1 item when readable is true")
        return self


class ExtractedInvoice(InvoiceFields):
    provider: Literal["gemini", "stub", "fallback"]
    prompt_version: str | None = None
