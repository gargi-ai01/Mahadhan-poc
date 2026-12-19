"""WhatsApp Cloud API webhook."""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import PlainTextResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_settings
from app.core.config import Settings
from app.core.errors import AuthError, InputError
from app.schemas.whatsapp import WhatsAppWebhook, WhatsAppWebhookResponse
from app.services import whatsapp

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/whatsapp", tags=["whatsapp"])

MAX_WEBHOOK_BYTES = 256 * 1024


async def verified_payload(
    request: Request, settings: Settings = Depends(get_settings)
) -> WhatsAppWebhook:
    """Read the raw body (needed for the signature), verify it, then parse it."""
    body = await request.body()
    if len(body) > MAX_WEBHOOK_BYTES:
        raise InputError("Payload too large.")
    if settings.whatsapp_app_secret and not whatsapp.is_valid_signature(
        body, request.headers.get("x-hub-signature-256"), settings.whatsapp_app_secret
    ):
        logger.warning("Rejected WhatsApp webhook with a bad signature")
        raise AuthError("Invalid signature.")
    try:
        return WhatsAppWebhook.model_validate_json(body or b"{}")
    except ValidationError as error:
        raise InputError("Unrecognised webhook payload.") from error


@router.get("/webhook", response_class=PlainTextResponse, response_model=None)
def verify_webhook(
    mode: str | None = Query(None, alias="hub.mode", max_length=32),
    token: str | None = Query(None, alias="hub.verify_token", max_length=200),
    challenge: str | None = Query(None, alias="hub.challenge", max_length=200),
    settings: Settings = Depends(get_settings),
) -> PlainTextResponse:
    """Meta's subscription handshake: echo the challenge when the token matches."""
    if mode == "subscribe" and token == settings.whatsapp_verify_token and challenge:
        return PlainTextResponse(challenge)
    return PlainTextResponse("Forbidden", status_code=403)


@router.post("/webhook", response_model=WhatsAppWebhookResponse)
def receive_messages(
    payload: WhatsAppWebhook = Depends(verified_payload),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> WhatsAppWebhookResponse:
    """Reply to greetings with the claim link."""
    return WhatsAppWebhookResponse(
        replies=whatsapp.handle_incoming(db, payload, settings=settings)
    )
