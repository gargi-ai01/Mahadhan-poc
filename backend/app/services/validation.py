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
# Fallback points per unit when an approved invoice has no SKU keyword match.
DEFAULT_POINTS_PER_UNIT = 20

AMOUNT_MISMATCH = FraudSignal(
    "AMOUNT_MISMATCH", "review", "Line amounts do not match the invoice total."
)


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


def normalize_text(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def lines_match_total(line_total: float, total: float, *, tax: float, discount: float) -> bool:
    """Bills print line amounts with or without tax and discount; any of these may add up."""
    expected = (line_total, line_total + tax, line_total - discount + tax)
    return min(abs(value - total) for value in expected) <= AMOUNT_TOLERANCE_INR


def calculate_points(lines: list[CheckedLine], *, allow_default: bool) -> int:
    eligible = [line for line in lines if line.eligible]
    if eligible:
        return sum(round(line.quantity * line.points_per_unit) for line in eligible)
    if allow_default:
        return sum(max(1, round(line.quantity)) * DEFAULT_POINTS_PER_UNIT for line in lines)
    return 0


def _match_lines(extracted: ExtractedInvoice, products: list[Product]) -> list[CheckedLine]:
    keyword_index = [
        (product, [normalize_text(key) for key in product.keywords.split(",") if key.strip()])
        for product in products
    ]
    checked: list[CheckedLine] = []
    for line in extracted.lines:
        hay = normalize_text(line.productName)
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
    # Skip AMOUNT_ZERO reject when the invoice itself could not be read;
    # unreadable invoices should go to manual review rather than hard-reject.
    amount_signal = (
        fraud.detect_amount_anomaly(extracted.amount) if extracted.readable else None
    )
    candidates = [
        fraud.validate_pin_code(pin_code),
        fraud.detect_suspicious_file(file_size=file_size),
        fraud.detect_rapid_resubmits(db, mobile),
        amount_signal,
    ]
    if not extracted.readable:
        reason = extracted.unreadableReason.strip() or "Invoice image is blank, blurry, or unreadable."
        # A failed read is our problem, not the photo's, so farmers are told different things.
        code = "READ_FAILED" if extracted.provider == "fallback" else "UNREADABLE_INVOICE"
        candidates.append(FraudSignal(code, "review", reason))
    # Compare every line (eligible or not) with the printed total: an invoice
    # that also lists a non-Mahadhan product is still internally consistent.
    # Account for separate taxAmount and discountAmount (plus minor round-off).
    line_total = sum(line.amount for line in lines)
    if extracted.amount and not lines_match_total(
        line_total, extracted.amount,
        tax=extracted.taxAmount, discount=extracted.discountAmount,
    ):
        candidates.append(AMOUNT_MISMATCH)
    return [signal for signal in candidates if signal]


def find_duplicate(db: Session, invoice_number: str, own_submission_id: str) -> Invoice | None:
    # shortcut: check-then-insert, so two simultaneous claims of one invoice can
    # both pass; add a unique index on a normalised invoice key before scale-up.
    return (
        db.query(Invoice)
        .join(Submission)
        .filter(
            Invoice.invoice_number == invoice_number,
            Submission.id != own_submission_id,
            Submission.deleted_at.is_(None),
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

    is_low_confidence = extracted.confidence < settings.ai_confidence_threshold

    invoice_num = extracted.invoiceNumber.strip()
    duplicate = find_duplicate(db, invoice_num, submission_id) if invoice_num else None
    duplicate_of_id: str | None = None
    if duplicate:
        duplicate_of_id = duplicate.id
        signals.append(
            FraudSignal(
                "DUPLICATE_INVOICE",
                "review",
                f"Duplicate invoice. Already claimed under submission {duplicate.submission_id}.",
            )
        )

    points = calculate_points(
        lines, allow_default=extracted.readable and not is_low_confidence
    )
    decision = fraud.decide(
        confidence=extracted.confidence,
        threshold=settings.ai_confidence_threshold,
        signals=signals,
    )
    return ValidationOutcome(decision, points, lines, signals, duplicate_of_id)
