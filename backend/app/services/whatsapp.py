"""
Module: app.services.whatsapp
Purpose: Verify WhatsApp webhook calls and answer "Hi" with the claim link (BR01).
"""
from __future__ import annotations

import hashlib
import hmac

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.schemas.whatsapp import WhatsAppReply, WhatsAppWebhook
from app.services.links import claim_url
from app.services.messaging import enqueue_whatsapp_message, welcome_claim_message

GREETINGS = frozenset({"hi", "hello", "hii", "hey", "namaste", "namaskar"})


def is_valid_signature(body: bytes, signature_header: str | None, app_secret: str) -> bool:
    """Meta signs each webhook body with the app secret (X-Hub-Signature-256)."""
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature_header.removeprefix("sha256="), expected)


def handle_incoming(
    db: Session, payload: WhatsAppWebhook, *, settings: Settings
) -> list[WhatsAppReply]:
    replies: list[WhatsAppReply] = []
    link = claim_url(settings, source="whatsapp")
    for entry in payload.entry:
        for change in entry.changes:
            for message in change.value.messages if change.value else []:
                text = (message.text.body if message.text else "").strip().lower()
                if not message.sender or text not in GREETINGS:
                    continue
                body = welcome_claim_message(link)
                logged = enqueue_whatsapp_message(
                    db,
                    to_mobile=message.sender,
                    template_key="welcome_claim_link",
                    body=body,
                    settings=settings,
                )
                replies.append(
                    WhatsAppReply(to=message.sender, text=body, link=link, message_id=logged.id)
                )
    return replies
