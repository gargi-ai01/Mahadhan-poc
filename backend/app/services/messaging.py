import logging
import re

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import OutboundMessage
from app.services.audit import write_audit

logger = logging.getLogger("mahadhan.messaging")


def _normalize_mobile(mobile: str) -> str:
    return re.sub(r"\D", "", mobile)[-10:]


def enqueue_whatsapp_message(
    db: Session,
    *,
    to_mobile: str,
    template_key: str,
    body: str,
    submission_id: str | None = None,
) -> OutboundMessage:
    settings = get_settings()
    mobile = _normalize_mobile(to_mobile)
    message = OutboundMessage(
        channel="whatsapp",
        to_mobile=mobile,
        template_key=template_key,
        body=body,
        submission_id=submission_id,
        status="QUEUED" if settings.whatsapp_send_enabled else "LOGGED",
    )
    db.add(message)
    db.commit()
    db.refresh(message)

    if settings.whatsapp_send_enabled:
        logger.info(
            "queued for provider send id=%s to=%s template=%s",
            message.id,
            mobile,
            template_key,
        )
    else:
        logger.info(
            "logged outbound (provider not configured) id=%s to=%s template=%s",
            message.id,
            mobile,
            template_key,
        )

    if submission_id:
        write_audit(
            db,
            submission_id=submission_id,
            action="WHATSAPP_QUEUED",
            detail=f"{template_key} → {mobile}; status={message.status}",
        )
    return message


def welcome_claim_message(link: str) -> str:
    return (
        "Welcome to Mahadhan.\n\n"
        "Earn reward points on your Mahadhan fertilizer purchases.\n\n"
        "Open the link, upload your purchase invoice, and submit your details.\n\n"
        f"{link}"
    )


def reward_credit_message(*, points: int, transaction_id: str) -> str:
    return (
        "Thank you for choosing Mahadhan.\n\n"
        f"Your invoice is verified. {points} reward points are credited to your Mahadhan account on this mobile number.\n\n"
        f"Transaction ID: {transaction_id}"
    )
