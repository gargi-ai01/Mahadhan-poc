import json
import re
import time

from sqlalchemy.orm import Session, joinedload

from app.config import ROOT_DIR, get_settings
from app.models import Farmer, Invoice, InvoiceLine, Reward, Submission, utcnow
from app.services.audit import write_audit
from app.services.mahadhan import credit_reward_points
from app.services.messaging import enqueue_whatsapp_message, reward_credit_message
from app.services.ocr import extract_invoice_from_file
from app.services.referral import resolve_referral
from app.services.validation import validate_extracted_invoice

UPLOADS_DIR = ROOT_DIR / "uploads"


def _safe_name(file_name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]", "_", file_name)


async def create_submission(
    db: Session,
    *,
    farmer_name: str,
    pin_code: str,
    mobile: str,
    source: str | None,
    ref: str | None,
    campaign: str | None,
    typed_referral: str | None,
    file_name: str,
    mime_type: str,
    data: bytes,
) -> Submission:
    referral = resolve_referral(db, ref_from_url=ref, typed_referral=typed_referral)
    channel = (
        "influencer"
        if referral["influencerId"]
        else (source.strip() if source and source.strip() else "direct")
    )

    farmer = db.query(Farmer).filter(Farmer.mobile == mobile).first()
    if farmer:
        farmer.name = farmer_name
        farmer.pin_code = pin_code
        farmer.updated_at = utcnow()
    else:
        farmer = Farmer(mobile=mobile, name=farmer_name, pin_code=pin_code)
        db.add(farmer)
    db.flush()

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    stored_name = f"{int(time.time() * 1000)}-{_safe_name(file_name)}"
    (UPLOADS_DIR / stored_name).write_bytes(data)

    submission = Submission(
        channel=channel,
        campaign_id=campaign or None,
        referral_id=referral["referralId"],
        typed_referral=referral["typedReferral"],
        referral_conflict=referral["referralConflict"],
        status="SUBMITTED",
        farmer_name=farmer_name,
        pin_code=pin_code,
        mobile=mobile,
        farmer_id=farmer.id,
        influencer_id=referral["influencerId"],
    )
    invoice = Invoice(
        submission=submission,
        file_path=f"/api/uploads/{stored_name}",
        file_name=file_name,
        mime_type=mime_type or "application/octet-stream",
    )
    db.add(submission)
    db.add(invoice)
    db.commit()
    db.refresh(submission)
    db.refresh(invoice)

    write_audit(
        db,
        submission_id=submission.id,
        action="SUBMITTED",
        detail=f"channel={channel}; referral={referral['referralId'] or 'none'}",
    )

    extracted = await extract_invoice_from_file(
        file_name=file_name,
        file_size=len(data),
        mime_type=mime_type or "application/octet-stream",
        data=data,
    )
    validation = await validate_extracted_invoice(
        db,
        extracted,
        mobile=mobile,
        pin_code=pin_code,
        file_name=file_name,
        file_size=len(data),
    )

    if validation["fraudSignals"]:
        write_audit(
            db,
            submission_id=submission.id,
            action="FRAUD_SIGNALS",
            detail=", ".join(
                f"{signal['code']}:{signal['severity']}"
                for signal in validation["fraudSignals"]
            ),
        )

    invoice.invoice_number = extracted["invoiceNumber"]
    invoice.invoice_date = extracted["invoiceDate"]
    invoice.dealer_name = extracted["dealerName"]
    invoice.amount = extracted["amount"]
    invoice.confidence = extracted["confidence"]
    invoice.extracted_json = json.dumps(extracted)
    invoice.duplicate_of_id = validation.get("duplicateOfId")
    for line in validation["lines"]:
        db.add(
            InvoiceLine(
                invoice_id=invoice.id,
                product_name=line["productName"],
                quantity=line["quantity"],
                amount=line["amount"],
                matched_sku=line["matchedSku"],
                eligible=line["eligible"],
            )
        )
    db.commit()

    write_audit(
        db,
        submission_id=submission.id,
        action="EXTRACTED",
        detail=(
            f"provider={extracted['provider']}; invoice={extracted['invoiceNumber']}; "
            f"confidence={extracted['confidence']}"
        ),
    )

    status = validation["status"]
    rejection_reason = validation.get("rejectionReason")
    points = validation["points"]
    settings = get_settings()

    if status == "APPROVED":
        write_audit(
            db,
            submission_id=submission.id,
            action="AUTO_APPROVED",
            detail=(
                f"confidence={extracted['confidence']}; "
                f"threshold={settings.ai_confidence_threshold}"
            ),
        )
        credit = await credit_reward_points(
            mobile=mobile, points=points, submission_id=submission.id
        )
        db.add(
            Reward(
                submission_id=submission.id,
                points=points,
                transaction_id=credit["transactionId"],
                status="CREDITED",
                credited_at=utcnow(),
            )
        )
        status = "CREDITED"
        db.commit()
        write_audit(
            db,
            submission_id=submission.id,
            action="CREDITED",
            detail=f"points={points}; txn={credit['transactionId']}",
        )
        enqueue_whatsapp_message(
            db,
            to_mobile=mobile,
            template_key="reward_credit",
            body=reward_credit_message(
                points=points, transaction_id=credit["transactionId"]
            ),
            submission_id=submission.id,
        )
    else:
        if points > 0:
            db.add(
                Reward(
                    submission_id=submission.id,
                    points=points,
                    status="PENDING" if status == "MANUAL_REVIEW" else "BLOCKED",
                )
            )
        write_audit(
            db,
            submission_id=submission.id,
            action=status,
            detail=rejection_reason,
        )

    submission.status = status
    submission.rejection_reason = rejection_reason
    submission.points_calculated = points
    submission.updated_at = utcnow()
    db.commit()

    return (
        db.query(Submission)
        .options(
            joinedload(Submission.invoice).joinedload(Invoice.lines),
            joinedload(Submission.reward),
            joinedload(Submission.influencer),
        )
        .filter(Submission.id == submission.id)
        .one()
    )
