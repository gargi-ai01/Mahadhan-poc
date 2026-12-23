"""
Module: app.services.corrections
Purpose: Let an admin fix what the AI misread before deciding a claim. Points,
matching, totals and duplicates are recalculated; the AI's own reading is kept.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.clock import utcnow
from app.core.errors import ConflictError, InputError, NotFoundError
from app.models import (
    Invoice,
    InvoiceLine,
    Product,
    Reward,
    RewardStatus,
    Submission,
    SubmissionStatus,
)
from app.schemas.admin import CorrectionRequest
from app.services import fraud
from app.services.audit import write_audit
from app.services.fraud import FraudSignal
from app.services.validation import (
    AMOUNT_MISMATCH,
    CheckedLine,
    calculate_points,
    find_duplicate,
    lines_match_total,
)

READY = "Details corrected by an admin. Ready for a decision."


@dataclass(frozen=True)
class Reading:
    """The figures the case page shows and checks: corrected if there is a correction."""

    tax: float
    discount: float
    lines_match: bool
    corrected: bool


def current_reading(invoice: Invoice) -> Reading:
    try:
        data = json.loads(invoice.corrected_json or invoice.extracted_json or "{}")
    except json.JSONDecodeError:
        data = {}
    tax, discount = float(data.get("taxAmount") or 0), float(data.get("discountAmount") or 0)
    return Reading(
        tax=tax,
        discount=discount,
        lines_match=lines_match_total(
            sum(line.amount or 0 for line in invoice.lines), invoice.amount or 0,
            tax=tax, discount=discount,
        ),
        corrected=invoice.corrected_json is not None,
    )


def _checked_lines(db: Session, body: CorrectionRequest) -> list[CheckedLine]:
    products = {product.sku: product for product in db.query(Product).all()}
    lines: list[CheckedLine] = []
    for line in body.lines:
        product = products.get(line.sku) if line.sku else None
        if line.sku and product is None:
            raise InputError(f"Product {line.sku} does not exist. Reload the page.")
        lines.append(
            CheckedLine(
                product_name=line.product_name,
                quantity=line.quantity,
                amount=line.amount,
                matched_sku=product.sku if product else None,
                points_per_unit=product.points_per_unit if product else 0,
            )
        )
    return lines


def _snapshot(invoice: Invoice, points: int | None) -> str:
    lines = "; ".join(
        f"{line.product_name} x{line.quantity or 0:g} = {line.amount or 0:g}"
        for line in invoice.lines
    )
    return (
        f"{invoice.invoice_number or 'no number'}, {invoice.invoice_date or 'no date'}, "
        f"{invoice.dealer_name or 'no dealer'}, total {invoice.amount or 0:g}, "
        f"{points or 0} points [{lines or 'no lines'}]"
    )


def correct_invoice(
    db: Session, submission_id: str, body: CorrectionRequest, *, actor: str
) -> Submission:
    submission = db.get(Submission, submission_id)
    if submission is None or submission.deleted_at is not None or submission.invoice is None:
        raise NotFoundError("Case not found.")
    if submission.status != SubmissionStatus.MANUAL_REVIEW:
        raise ConflictError("Only a claim that needs review can be corrected.")

    invoice = submission.invoice
    before = _snapshot(invoice, submission.points_calculated)
    lines = _checked_lines(db, body)
    points = calculate_points(lines, allow_default=True)
    duplicate = find_duplicate(db, body.invoice_number, submission_id)

    signals = [
        fraud.validate_pin_code(submission.pin_code),
        fraud.detect_amount_anomaly(body.amount),
    ]
    if not lines_match_total(
        sum(line.amount for line in lines), body.amount,
        tax=body.tax_amount, discount=body.discount_amount,
    ):
        signals.append(AMOUNT_MISMATCH)
    if duplicate:
        signals.append(
            FraudSignal(
                "DUPLICATE_INVOICE", "review",
                f"Duplicate invoice. Already claimed under submission {duplicate.submission_id}.",
            )
        )
    open_signals = [signal for signal in signals if signal]

    # Conditional, so a correction can never land after someone else's decision.
    result = db.execute(
        update(Submission)
        .where(
            Submission.id == submission_id,
            Submission.status == SubmissionStatus.MANUAL_REVIEW,
            Submission.deleted_at.is_(None),
        )
        .values(
            points_calculated=points,
            rejection_reason=" ".join(s.message for s in open_signals) or READY,
            reason_code=fraud.main_code(open_signals) or "CORRECTED",
            updated_at=utcnow(),
        )
    )
    if result.rowcount != 1:
        db.rollback()
        raise ConflictError("This case has already been decided.")

    invoice.invoice_number = body.invoice_number
    invoice.invoice_date = body.invoice_date.isoformat()
    invoice.dealer_name = body.dealer_name
    invoice.amount = body.amount
    invoice.duplicate_of_id = duplicate.id if duplicate else None
    invoice.corrected_json = body.model_dump_json(by_alias=True)
    invoice.lines = [
        InvoiceLine(
            product_name=line.product_name, quantity=line.quantity, amount=line.amount,
            matched_sku=line.matched_sku, eligible=line.eligible,
        )
        for line in lines
    ]
    if submission.reward:
        submission.reward.points = points
    elif points:
        db.add(Reward(submission_id=submission_id, points=points, status=RewardStatus.PENDING))
    db.commit()
    write_audit(
        db, submission_id=submission_id, action="INVOICE_CORRECTED", actor=actor,
        detail=f"Before: {before}. After: {_snapshot(invoice, points)}.",
    )
    return submission
