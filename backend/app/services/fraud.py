"""
Module: app.services.fraud
Purpose: Fraud signals, and the single place that turns confidence plus signals
into a submission decision.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

from sqlalchemy.orm import Session

from app.core.clock import utcnow
from app.models import Submission, SubmissionStatus

Severity = Literal["reject", "review"]

RAPID_WINDOW_MINUTES = 15
RAPID_MAX_SUBMISSIONS = 3
MIN_FILE_BYTES = 800
HIGH_AMOUNT_INR = 250_000

# First two digits of PIN codes in the regions the programme operates in.
VALID_PIN_PREFIXES = frozenset(
    {"12", "13", "40", "41", "42", "43", "44", "56", "57", "58", "59", "60"}
    | {str(prefix) for prefix in range(70, 86)}
)


@dataclass(frozen=True)
class FraudSignal:
    code: str
    severity: Severity
    message: str


@dataclass(frozen=True)
class Decision:
    status: SubmissionStatus
    reason: str | None = None
    code: str | None = None


def validate_pin_code(pin_code: str) -> FraudSignal | None:
    if not re.fullmatch(r"\d{6}", pin_code):
        return FraudSignal("PIN_FORMAT", "reject", "PIN code must be exactly 6 digits.")
    if re.fullmatch(r"(\d)\1{5}", pin_code):
        return FraudSignal("PIN_REPEATED", "reject", "PIN code looks invalid.")
    if pin_code[:2] not in VALID_PIN_PREFIXES:
        return FraudSignal(
            "PIN_UNKNOWN_REGION", "review", "PIN code is outside the usual operating regions."
        )
    return None


def detect_rapid_resubmits(db: Session, mobile: str) -> FraudSignal | None:
    since = utcnow() - timedelta(minutes=RAPID_WINDOW_MINUTES)
    recent = (
        db.query(Submission)
        .filter(
            Submission.mobile == mobile,
            Submission.created_at > since,
            Submission.deleted_at.is_(None),
        )
        .count()
    )
    # The submission being processed is already saved, so it counts itself.
    if recent >= RAPID_MAX_SUBMISSIONS:
        return FraudSignal(
            "RAPID_RESUBMIT",
            "review",
            f"{recent} invoices from this mobile in the last {RAPID_WINDOW_MINUTES} minutes.",
        )
    return None


def detect_suspicious_file(*, file_size: int) -> FraudSignal | None:
    # Oversized files never get here: the claims router rejects them with 413.
    if file_size < MIN_FILE_BYTES:
        return FraudSignal(
            "FILE_TOO_SMALL", "review", "Uploaded file is unusually small for an invoice photo."
        )
    return None


def detect_amount_anomaly(amount: float | None) -> FraudSignal | None:
    if amount is None:
        return None
    if amount <= 0:
        return FraudSignal("AMOUNT_ZERO", "reject", "Invoice amount must be greater than zero.")
    if amount > HIGH_AMOUNT_INR:
        return FraudSignal("AMOUNT_HIGH", "review", "Invoice amount is unusually high.")
    return None


# When several checks fire, the one most useful to the farmer names the outcome.
_CODE_PRIORITY = ("DUPLICATE_INVOICE", "UNREADABLE_INVOICE", "READ_FAILED")


def main_code(signals: list[FraudSignal]) -> str | None:
    codes = [signal.code for signal in signals]
    return next((code for code in _CODE_PRIORITY if code in codes), codes[0] if codes else None)


def decide(*, confidence: float, threshold: float, signals: list[FraudSignal]) -> Decision:
    """Reject on any hard signal; otherwise hold for review on low confidence or
    any review signal; otherwise approve. Points are never auto-credited while a
    review signal is open (BR16)."""
    hard = next((signal for signal in signals if signal.severity == "reject"), None)
    if hard:
        return Decision(SubmissionStatus.REJECTED, hard.message, hard.code)

    reasons: list[str] = [signal.message for signal in signals if signal.severity == "review"]
    if confidence < threshold or reasons:
        reason = " ".join(reasons) if reasons else "Low confidence score."
        code = main_code([s for s in signals if s.severity == "review"])
        if confidence < threshold and code not in _CODE_PRIORITY:
            code = "LOW_CONFIDENCE"
        return Decision(SubmissionStatus.MANUAL_REVIEW, reason, code)
    return Decision(SubmissionStatus.APPROVED)
