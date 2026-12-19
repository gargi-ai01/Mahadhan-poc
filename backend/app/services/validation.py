import re
from typing import Any

from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.models import Invoice, Product, Submission
from app.services.fraud import (
    FraudSignal,
    apply_hard_rejects,
    detect_amount_anomaly,
    detect_rapid_resubmits,
    detect_suspicious_file,
    validate_pin_code,
)
from app.services.ocr import ExtractedInvoice


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


async def validate_extracted_invoice(
    db: Session,
    extracted: ExtractedInvoice,
    *,
    mobile: str,
    pin_code: str,
    file_name: str,
    file_size: int,
) -> dict[str, Any]:
    products = db.query(Product).filter(Product.active.is_(True)).all()
    fraud_signals: list[FraudSignal] = []

    pin_signal = validate_pin_code(pin_code)
    if pin_signal:
        fraud_signals.append(pin_signal)

    file_signal = detect_suspicious_file(file_name=file_name, file_size=file_size)
    if file_signal:
        fraud_signals.append(file_signal)

    rapid_signal = detect_rapid_resubmits(db, mobile)
    if rapid_signal:
        fraud_signals.append(rapid_signal)

    amount_signal = detect_amount_anomaly(extracted["amount"])
    if amount_signal:
        fraud_signals.append(amount_signal)

    lines: list[dict[str, Any]] = []
    for line in extracted["lines"]:
        hay = _normalize(line["productName"])
        match = None
        for product in products:
            keys = [_normalize(key) for key in product.keywords.split(",")]
            if any(key and (key in hay or hay in key) for key in keys):
                match = product
                break
        lines.append(
            {
                "productName": line["productName"],
                "quantity": line["quantity"],
                "amount": line["amount"],
                "matchedSku": match.sku if match else None,
                "eligible": bool(match),
                "pointsPerUnit": match.points_per_unit if match else 0,
            }
        )

    eligible_lines = [line for line in lines if line["eligible"]]
    if not eligible_lines:
        return {
            "status": "REJECTED",
            "rejectionReason": "No eligible Mahadhan / Deepak product found on the invoice.",
            "points": 0,
            "lines": lines,
            "fraudSignals": fraud_signals,
        }

    line_total = sum(line["amount"] or 0 for line in eligible_lines)
    if extracted["amount"] and abs(line_total - extracted["amount"]) > 1:
        fraud_signals.append(
            {
                "code": "AMOUNT_MISMATCH",
                "severity": "review",
                "message": "Line amounts do not match the invoice total.",
            }
        )

    duplicate_of_id = None
    if extracted["invoiceNumber"]:
        duplicate = (
            db.query(Invoice)
            .options(joinedload(Invoice.submission))
            .join(Submission)
            .filter(
                Invoice.invoice_number == extracted["invoiceNumber"],
                Submission.status.in_(["APPROVED", "CREDITED", "MANUAL_REVIEW"]),
            )
            .first()
        )
        if duplicate:
            return {
                "status": "REJECTED",
                "rejectionReason": (
                    f"Duplicate invoice. Already claimed under submission {duplicate.submission_id}."
                ),
                "points": 0,
                "lines": lines,
                "duplicateOfId": duplicate.id,
                "fraudSignals": fraud_signals,
            }

    points = 0
    for line in eligible_lines:
        qty = line["quantity"] or 0
        points += round(qty * line["pointsPerUnit"])

    settings = get_settings()
    if extracted["confidence"] < settings.ai_confidence_threshold:
        decision = {
            "status": "MANUAL_REVIEW",
            "rejectionReason": (
                f"AI confidence is below the approval threshold ({settings.ai_confidence_threshold})."
            ),
        }
    else:
        decision = {"status": "APPROVED"}

    decision = apply_hard_rejects(decision, fraud_signals)

    return {
        "status": decision["status"],
        "rejectionReason": decision.get("rejectionReason"),
        "points": points,
        "lines": lines,
        "duplicateOfId": duplicate_of_id,
        "fraudSignals": fraud_signals,
    }
