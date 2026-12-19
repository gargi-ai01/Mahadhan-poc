"""WhatsApp Cloud API webhook payload (only the fields we read) and our reply."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import ApiModel


class _Lenient(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)


class WhatsAppText(_Lenient):
    body: str = Field(default="", max_length=4096)


class WhatsAppMessage(_Lenient):
    sender: str | None = Field(default=None, alias="from", max_length=20)
    text: WhatsAppText | None = None


class WhatsAppValue(_Lenient):
    messages: list[WhatsAppMessage] = Field(default_factory=list, max_length=100)


class WhatsAppChange(_Lenient):
    value: WhatsAppValue | None = None


class WhatsAppEntry(_Lenient):
    changes: list[WhatsAppChange] = Field(default_factory=list, max_length=100)


class WhatsAppWebhook(_Lenient):
    entry: list[WhatsAppEntry] = Field(default_factory=list, max_length=100)


class WhatsAppReply(ApiModel):
    to: str
    text: str
    link: str
    message_id: str


class WhatsAppWebhookResponse(ApiModel):
    ok: Literal[True] = True
    replies: list[WhatsAppReply]
