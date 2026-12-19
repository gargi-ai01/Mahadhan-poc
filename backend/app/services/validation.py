"""
Module: app.services.validation
Purpose: Check an extracted invoice: eligible products, totals, duplicates,
points, and the final decision.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Invoice, Product, Submission, SubmissionStatus
from app.models.submission import CLAIMED_STATUSES
from app.schemas.ocr import ExtractedInvoice
from app.services import fraud
from app.services.fraud import Decision, FraudSignal

# Tolerance for rounding between printed line amounts and the printed total.
AMOUNT_TOLERANCE_INR = 1.0


@dataclass(frozen=True)
class CheckedLine:
    product_name: str
    quantity: float
    amount: float
    matched_sku: str | None
    points_per_unit: int

    @property
    def eligible(self) -> bool:
        return self.matched_sku is not None


@dataclass
class ValidationOutcome:
    decision: Decision
    points: int
    lines: list[CheckedLine]
    fraud_signals: list[FraudSignal] = field(default_factory=list)
    duplicate_of_id: str | None = None


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _match_lines(extracted: ExtractedInvoice, products: list[Product]) -> list[CheckedLine]:
    keyword_index = [
        (product, [_normalize(key) for key in product.keywords.split(",") if key.strip()])
        for product in products
    ]
    checked: list[CheckedLine] = []
    for line in extracted.lines:
        hay = _normalize(line.productName)
        match = next(
            (
                product
                for product, keys in keyword_index
                if any(key in hay or (hay and hay in key) for key in keys)
            ),
            None,
        )
        checked.append(
            CheckedLine(
                product_name=line.productName,
                quantity=line.quantity,
                amount=line.amount,
                matched_sku=match.sku if match else None,
                points_per_unit=match.points_per_unit if match else 0,
            )
        )
    return checked


def _collect_signals(
    db: Session,
    extracted: ExtractedInvoice,
    lines: list[CheckedLine],
    *,
    mobile: str,
    pin_code: str,
    file_size: int,
) -> list[FraudSignal]:
    candidates = [
        fraud.validate_pin_code(pin_code),
        fraud.detect_suspicious_file(file_size=file_size),
        fraud.detect_rapid_resubmits(db, mobile),
        fraud.detect_amount_anomaly(extracted.amount),
    ]
    # Compare every line (eligible or not) with the printed total: an invoice
    # that also lists a non-Mahadhan product is still internally consistent.
    line_total = sum(line.amount for line in lines)
    if extracted.amount and abs(line_total - extracted.amount) > AMOUNT_TOLERANCE_INR:
        candidates.append(
            FraudSignal(
                "AMOUNT_MISMATCH", "review", "Line amounts do not match the invoice total."
            )
        )
    return [signal for signal in candidates if signal]


def _find_duplicate(db: Session, invoice_number: str, own_submission_id: str) -> Invoice | None:
    # shortcut: check-then-insert, so two simultaneous claims of one invoice can
    # both pass; add a unique index on a normalised invoice key before scale-up.
    return (
        db.query(Invoice)
        .join(Submission)
        .filter(
            Invoice.invoice_number == invoice_number,
            Submission.id != own_submission_id,
            Submission.status.in_([status.value for status in CLAIMED_STATUSES]),
        )
        .first()
    )


def validate_extracted_invoice(
    db: Session,
    extracted: ExtractedInvoice,
    *,
    submission_id: str,
    mobile: str,
    pin_code: str,
    file_size: int,
    settings: Settings,
) -> ValidationOutcome:
    products = db.query(Product).filter(Product.active.is_(True)).all()
    lines = _match_lines(extracted, products)
    signals = _collect_signals(
        db, extracted, lines, mobile=mobile, pin_code=pin_code, file_size=file_size
    )

    eligible = [line for line in lines if line.eligible]
    if not eligible:
        reason = "No eligible Mahadhan / Deepak product found on the invoice."
        return ValidationOutcome(Decision(SubmissionStatus.REJECTED, reason), 0, lines, signals)

    duplicate = _find_duplicate(db, extracted.invoiceNumber, submission_id)
    if duplicate:
        reason = f"Duplicate invoice. Already claimed under submission {duplicate.submission_id}."
        return ValidationOutcome(
            Decision(SubmissionStatus.REJECTED, reason), 0, lines, signals, duplicate.id
        )

    points = sum(round(line.quantity * line.points_per_unit) for line in eligible)
    decision = fraud.decide(
        confidence=extracted.confidence,
        threshold=settings.ai_confidence_threshold,
        signals=signals,
    )
    return ValidationOutcome(decision, points, lines, signals)
