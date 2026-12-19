"""OTP request and response bodies."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import Field

from app.schemas.common import ApiModel


class OtpSendRequest(ApiModel):
    mobile: str = Field(min_length=10, max_length=20)


class OtpSendResponse(ApiModel):
    ok: Literal[True] = True
    mobile: str
    expires_at: datetime
    debug_code: str | None = None
    message: str


class OtpVerifyRequest(ApiModel):
    mobile: str = Field(min_length=10, max_length=20)
    code: str = Field(min_length=4, max_length=12)


class OtpVerifyResponse(ApiModel):
    ok: Literal[True] = True
    mobile: str
