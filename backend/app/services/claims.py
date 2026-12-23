"""
Module: app.services.claims
Purpose: The farmer claim pipeline: accept mobile, store invoice, read it, check
it, decide, and credit when approved.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from sqlalchemy.orm import Session, joinedload

from app.clients.gemini import GeminiClient
from app.clients.mahadhan import MahadhanClient
from app.clients.sms import SmsClient
from app.core.clock import utcnow
from app.core.config import Settings
from app.core.errors import InputError
from app.core.privacy import is_valid_indian_mobile, normalize_mobile
from app.core.templating import format_datetime
from app.models import (
    Farmer,
    Invoice,
    InvoiceLine,
    Reward,
    RewardStatus,
    Submission,
    SubmissionStatus,
)
from app.schemas.claims import ClaimInput, ClaimResult, ClaimStatusItem, PublicReason
from app.schemas.ocr import ExtractedInvoice
from app.services import ocr, storage
from app.services.audit import write_audit
from app.services.referral import resolve_referral
from app.services.rewards import credit_submission
from app.services.validation import ValidationOutcome, validate_extracted_invoice

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class InvoiceUpload:
    data: bytes
    file_name: str
    content_type: str | None


@dataclass(frozen=True)
class ClaimDependencies:
    settings: Settings
    sms: SmsClient
    gemini: GeminiClient | None
    mahadhan: MahadhanClient


def _check_fields(claim: ClaimInput, upload: InvoiceUpload) -> None:
    if not claim.farmer_name or not claim.pin_code or not claim.mobile:
        raise InputError("Name, phone number and PIN code are required.", code="fields_required")
    if not re.fullmatch(r"\d{6}", claim.pin_code):
        raise InputError("PIN code must be 6 digits.", code="pin_invalid")
    if not upload.data:
        raise InputError("Upload a clear photo or PDF of the invoice.", code="file_required")
    storage.resolve_type(upload.file_name, upload.content_type)


def _accepted_mobile(claim: ClaimInput) -> str:
    # shortcut: claim path skips OTP (scoped exception vs PRD BR03), restore require_verified_mobile when OTP returns
    _ = claim.otp  # still accepted on the form for older clients; ignored here
    mobile = normalize_mobile(claim.mobile)
    if not is_valid_indian_mobile(mobile):
        raise InputError("Enter a valid 10-digit mobile number.", code="mobile_invalid")
    return mobile


def _create_records(
    db: Session, claim: ClaimInput, mobile: str, upload: InvoiceUpload, settings: Settings
) -> tuple[Submission, Invoice]:
    referral = resolve_referral(db, ref_from_url=claim.ref, typed_referral=claim.typed_referral)
    channel = "influencer" if referral.influencer_id else (claim.source or "direct")

    farmer = db.query(Farmer).filter(Farmer.mobile == mobile).first()
    if farmer is None:
        farmer = Farmer(mobile=mobile)
        db.add(farmer)
    farmer.name = claim.farmer_name
    farmer.pin_code = claim.pin_code
    db.flush()

    stored = storage.save_upload(
        upload.data, file_name=upload.file_name, content_type=upload.content_type,
        settings=settings,
    )
    submission = Submission(
        channel=channel,
        campaign_id=claim.campaign,
        referral_id=referral.referral_id,
        typed_referral=referral.typed_referral,
        referral_conflict=referral.conflict,
        status=SubmissionStatus.SUBMITTED,
        farmer_name=claim.farmer_name,
        pin_code=claim.pin_code,
        mobile=mobile,
        farmer_id=farmer.id,
        influencer_id=referral.influencer_id,
    )
    invoice = Invoice(
        submission=submission,
        file_path=stored.stored_name,
        file_name=upload.file_name[:200],
        mime_type=stored.mime_type,
    )
    db.add_all([submission, invoice])
    db.commit()
    write_audit(
        db,
        submission_id=submission.id,
        action="SUBMITTED",
        detail=(
            f"channel={channel}; referral={referral.referral_id or 'none'}"
            f"{'; referral_conflict' if referral.conflict else ''}"
        ),
    )
    return submission, invoice


def _store_extraction(
    db: Session, submission: Submission, invoice: Invoice,
    extracted: ExtractedInvoice, outcome: ValidationOutcome,
) -> None:
    if outcome.fraud_signals:
        write_audit(
            db,
            submission_id=submission.id,
            action="FRAUD_SIGNALS",
            detail=", ".join(f"{s.code}:{s.severity}" for s in outcome.fraud_signals),
        )
    invoice.invoice_number = extracted.invoiceNumber
    invoice.invoice_date = extracted.invoiceDate
    invoice.dealer_name = extracted.dealerName
    invoice.amount = extracted.amount
    invoice.confidence = extracted.confidence
    invoice.extracted_json = extracted.model_dump_json()
    invoice.duplicate_of_id = outcome.duplicate_of_id
    db.add_all(
        InvoiceLine(
            invoice_id=invoice.id,
            product_name=line.product_name,
            quantity=line.quantity,
            amount=line.amount,
            matched_sku=line.matched_sku,
            eligible=line.eligible,
        )
        for line in outcome.lines
    )
    db.commit()
    write_audit(
        db,
        submission_id=submission.id,
        action="EXTRACTED",
        detail=(
            f"provider={extracted.provider}; invoice={extracted.invoiceNumber}; "
            f"confidence={extracted.confidence}"
        ),
    )


def _apply_decision(
    db: Session, submission: Submission, outcome: ValidationOutcome, deps: ClaimDependencies
) -> None:
    decision = outcome.decision
    submission.status = decision.status
    submission.rejection_reason = decision.reason
    submission.reason_code = decision.code
    submission.points_calculated = outcome.points
    submission.updated_at = utcnow()

    if decision.status == SubmissionStatus.APPROVED:
        db.commit()
        write_audit(
            db, submission_id=submission.id, action="AUTO_APPROVED",
            detail=f"threshold={deps.settings.ai_confidence_threshold}",
        )
        credit_submission(
            db, submission, client=deps.mahadhan, settings=deps.settings, actor="system"
        )
        return

    if outcome.points > 0:
        db.add(
            Reward(
                submission_id=submission.id,
                points=outcome.points,
                status=(
                    RewardStatus.PENDING
                    if decision.status == SubmissionStatus.MANUAL_REVIEW
                    else RewardStatus.BLOCKED
                ),
            )
        )
    db.commit()
    write_audit(db, submission_id=submission.id, action=decision.status, detail=decision.reason)


def submit_claim(
    db: Session, claim: ClaimInput, upload: InvoiceUpload, deps: ClaimDependencies
) -> Submission:
    _check_fields(claim, upload)
    mobile = _accepted_mobile(claim)
    submission, invoice = _create_records(db, claim, mobile, upload, deps.settings)

    extracted = ocr.extract_invoice(
        client=deps.gemini,
        file_name=upload.file_name,
        mime_type=invoice.mime_type,
        data=upload.data,
        repair_retries=deps.settings.gemini_repair_retries,
    )
    outcome = validate_extracted_invoice(
        db, extracted,
        submission_id=submission.id, mobile=mobile, pin_code=claim.pin_code,
        file_size=len(upload.data), settings=deps.settings,
    )
    _store_extraction(db, submission, invoice, extracted, outcome)
    _apply_decision(db, submission, outcome, deps)
    logger.info("Claim %s finished with status %s", submission.id, submission.status)
    return load_submission(db, submission.id)


def load_submission(db: Session, submission_id: str) -> Submission:
    return (
        db.query(Submission)
        .options(
            joinedload(Submission.invoice).joinedload(Invoice.lines),
            joinedload(Submission.reward),
            joinedload(Submission.influencer),
        )
        .filter(Submission.id == submission_id)
        .one()
    )


_UNCLEAR = {"UNREADABLE_INVOICE", "LOW_CONFIDENCE"}
# Points are shown to the farmer only once the bill has been accepted.
_ACCEPTED = {SubmissionStatus.APPROVED, SubmissionStatus.CREDITED, SubmissionStatus.CREDIT_FAILED}


def public_reason(submission: Submission) -> PublicReason | None:
    """What the farmer is told. Check wording, scores and admin notes stay internal."""
    code = submission.reason_code or ""
    if submission.status == SubmissionStatus.MANUAL_REVIEW:
        if code == "DUPLICATE_INVOICE":
            return "already_claimed"
        return "unclear_photo" if code in _UNCLEAR else "being_checked"
    if submission.status == SubmissionStatus.REJECTED:
        return "pin_invalid" if code.startswith("PIN_") else "not_accepted"
    return None


def public_points(submission: Submission) -> int | None:
    return submission.points_calculated if submission.status in _ACCEPTED else None


def to_claim_result(submission: Submission) -> ClaimResult:
    invoice, reward = submission.invoice, submission.reward
    return ClaimResult(
        id=submission.id,
        status=submission.status,
        reason=public_reason(submission),
        points=public_points(submission),
        transaction_id=reward.transaction_id if reward else None,
        referral_id=submission.referral_id,
        channel=submission.channel,
        invoice_number=(invoice.invoice_number if invoice else None) or None,
    )


def list_claims_for_mobile(db: Session, mobile: str, *, limit: int = 20) -> list[Submission]:
    return (
        db.query(Submission)
        .options(joinedload(Submission.invoice), joinedload(Submission.reward))
        .filter(Submission.mobile == mobile, Submission.deleted_at.is_(None))
        .order_by(Submission.created_at.desc())
        .limit(limit)
        .all()
    )


def to_claim_status_item(submission: Submission) -> ClaimStatusItem:
    invoice, reward = submission.invoice, submission.reward
    return ClaimStatusItem(
        id=submission.id,
        status=submission.status,
        reason=public_reason(submission),
        points=public_points(submission),
        invoice_number=invoice.invoice_number if invoice else None,
        dealer_name=invoice.dealer_name if invoice else None,
        amount=invoice.amount if invoice else None,
        transaction_id=reward.transaction_id if reward else None,
        created_at=format_datetime(submission.created_at),
    )
