import re
from datetime import timedelta
from typing import Literal, TypedDict

from sqlalchemy.orm import Session

from app.models import Submission, utcnow

Severity = Literal["reject", "review"]


class FraudSignal(TypedDict):
    code: str
    severity: Severity
    message: str


VALID_PIN_PREFIXES = {
    "40",
    "41",
    "42",
    "43",
    "44",
    "13",
    "12",
    "56",
    "57",
    "58",
    "59",
    "60",
    "70",
    "71",
    "72",
    "73",
    "74",
    "75",
    "76",
    "77",
    "78",
    "79",
    "80",
    "81",
    "82",
    "83",
    "84",
    "85",
}


def validate_pin_code(pin_code: str) -> FraudSignal | None:
    if not re.fullmatch(r"\d{6}", pin_code):
        return {
            "code": "PIN_FORMAT",
            "severity": "reject",
            "message": "PIN code must be exactly 6 digits.",
        }
    if re.fullmatch(r"(\d)\1{5}", pin_code):
        return {
            "code": "PIN_REPEATED",
            "severity": "reject",
            "message": "PIN code looks invalid.",
        }
    prefix = pin_code[:2]
    if prefix not in VALID_PIN_PREFIXES:
        return {
            "code": "PIN_UNKNOWN_REGION",
            "severity": "review",
            "message": "PIN code is outside the usual operating regions.",
        }
    return None


def detect_rapid_resubmits(db: Session, mobile: str) -> FraudSignal | None:
    since = utcnow() - timedelta(minutes=15)
    recent = (
        db.query(Submission)
        .filter(Submission.mobile == mobile, Submission.created_at > since)
        .count()
    )
    if recent >= 3:
        return {
            "code": "RAPID_RESUBMIT",
            "severity": "review",
            "message": "Multiple invoices submitted from this mobile in the last 15 minutes.",
        }
    return None


def detect_suspicious_file(*, file_name: str, file_size: int) -> FraudSignal | None:
    del file_name
    if file_size < 800:
        return {
            "code": "FILE_TOO_SMALL",
            "severity": "review",
            "message": "Uploaded file is unusually small for an invoice photo.",
        }
    if file_size > 12 * 1024 * 1024:
        return {
            "code": "FILE_TOO_LARGE",
            "severity": "reject",
            "message": "Uploaded file is larger than 12 MB.",
        }
    return None


def detect_amount_anomaly(amount: float | None) -> FraudSignal | None:
    if amount is None:
        return None
    if amount <= 0:
        return {
            "code": "AMOUNT_ZERO",
            "severity": "reject",
            "message": "Invoice amount must be greater than zero.",
        }
    if amount > 250000:
        return {
            "code": "AMOUNT_HIGH",
            "severity": "review",
            "message": "Invoice amount is unusually high.",
        }
    return None


def apply_hard_rejects(
    current: dict,
    signals: list[FraudSignal],
) -> dict:
    if current["status"] == "REJECTED":
        return current
    hard = next((signal for signal in signals if signal["severity"] == "reject"), None)
    if hard:
        return {"status": "REJECTED", "rejectionReason": hard["message"]}
    return current
