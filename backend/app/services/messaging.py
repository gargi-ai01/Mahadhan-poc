"""
Module: app.services.messaging
Purpose: WhatsApp message templates and the outbound message log.
"""
from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.privacy import mask_mobile, normalize_mobile
from app.models import OutboundMessage
from app.services.audit import write_audit

logger = logging.getLogger(__name__)


def enqueue_whatsapp_message(
    db: Session,
    *,
    to_mobile: str,
    template_key: str,
    body: str,
    settings: Settings,
    submission_id: str | None = None,
) -> OutboundMessage:
    mobile = normalize_mobile(to_mobile)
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
    logger.info(
        "WhatsApp message %s id=%s to=%s template=%s",
        message.status.lower(),
        message.id,
        mask_mobile(mobile),
        template_key,
    )
    if submission_id:
        write_audit(
            db,
            submission_id=submission_id,
            action="WHATSAPP_QUEUED",
            detail=f"{template_key}; status={message.status}",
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
        f"Your invoice is verified. {points} reward points are credited to your "
        "Mahadhan account on this mobile number.\n\n"
        f"Transaction ID: {transaction_id}"
    )
