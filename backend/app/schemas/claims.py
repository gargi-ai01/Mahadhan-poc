"""Claim submission bodies."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.schemas.common import ApiModel

# Form field bounds, shared by the router and mirrored in claim.html.
NAME_MAX = 100
MOBILE_MAX = 20
PIN_LENGTH = 6
OTP_MAX = 12
TAG_MAX = 64  # source, ref, campaign, typed referral


@dataclass(frozen=True)
class ClaimInput:
    """Validated claim form, handed from the router to the claims service."""

    farmer_name: str
    pin_code: str
    mobile: str
    otp: str | None
    source: str | None
    ref: str | None
    campaign: str | None
    typed_referral: str | None


# The only explanations a farmer ever receives; each has text in frontend/i18n.
PublicReason = Literal[
    "unclear_photo", "already_claimed", "being_checked", "pin_invalid", "not_accepted"
]


class ClaimResult(ApiModel):
    id: str
    status: str
    reason: PublicReason | None = None
    points: int | None = None
    transaction_id: str | None = None
    referral_id: str | None = None
    channel: str
    invoice_number: str | None = None


class ClaimResponse(ApiModel):
    ok: Literal[True] = True
    submission: ClaimResult


class ClaimStatusItem(ApiModel):
    id: str
    status: str
    reason: PublicReason | None = None
    points: int | None = None
    invoice_number: str | None = None
    dealer_name: str | None = None
    amount: float | None = None
    transaction_id: str | None = None
    created_at: str


class ClaimStatusResponse(ApiModel):
    ok: Literal[True] = True
    mobile: str
    claims: list[ClaimStatusItem]
