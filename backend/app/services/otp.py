"""
Module: app.services.otp
Purpose: Issue and verify mobile OTPs with send limits and wrong-attempt limits.
"""
from __future__ import annotations

import hmac
import logging
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.clients.sms import SmsClient
from app.core.clock import utcnow
from app.core.config import Settings
from app.core.errors import InputError, RateLimitError
from app.core.privacy import is_valid_indian_mobile, mask_mobile, normalize_mobile
from app.models import OtpChallenge

logger = logging.getLogger(__name__)

DEV_OTP_CODE = "123456"
SEND_WINDOW_MINUTES = 10
# How long a verified OTP keeps authorising claims from that mobile.
VERIFIED_GRACE_MINUTES = 15


@dataclass(frozen=True)
class IssuedOtp:
    mobile: str
    expires_at: datetime
    debug_code: str | None


def _require_mobile(mobile_raw: str) -> str:
    mobile = normalize_mobile(mobile_raw)
    if not is_valid_indian_mobile(mobile):
        raise InputError("Enter a valid 10-digit mobile number.", code="mobile_invalid")
    return mobile


def issue_otp(db: Session, mobile_raw: str, *, settings: Settings, sms: SmsClient) -> IssuedOtp:
    mobile = _require_mobile(mobile_raw)
    since = utcnow() - timedelta(minutes=SEND_WINDOW_MINUTES)
    recent = (
        db.query(OtpChallenge)
        .filter(OtpChallenge.mobile == mobile, OtpChallenge.created_at > since)
        .count()
    )
    if recent >= settings.otp_max_sends_per_window:
        raise RateLimitError("Too many OTP requests. Wait a few minutes and try again.", code="otp_wait")

    code = DEV_OTP_CODE if settings.otp_dev_mode else f"{secrets.randbelow(1_000_000):06d}"
    expires_at = utcnow() + timedelta(minutes=settings.otp_ttl_minutes)
    db.add(OtpChallenge(mobile=mobile, code=code, expires_at=expires_at))
    db.commit()

    sms.send_otp(mobile=mobile, code=code)
    logger.info("OTP issued to %s", mask_mobile(mobile))
    return IssuedOtp(
        mobile=mobile,
        expires_at=expires_at,
        debug_code=code if settings.otp_dev_mode else None,
    )


def verify_otp(db: Session, mobile_raw: str, code: str, *, settings: Settings) -> str:
    """Verify the latest challenge for this mobile and return the normalised mobile.
    A challenge is burnt after too many wrong codes, so it cannot be brute-forced."""
    mobile = _require_mobile(mobile_raw)
    latest = (
        db.query(OtpChallenge)
        .filter(OtpChallenge.mobile == mobile)
        .order_by(OtpChallenge.created_at.desc())
        .first()
    )
    if latest is None:
        raise InputError("Send an OTP first, then enter the code.", code="otp_not_sent")
    if latest.expires_at <= utcnow():
        raise InputError("OTP expired. Send a new OTP.", code="otp_expired")
    if latest.failed_attempts >= settings.otp_max_wrong_attempts:
        raise RateLimitError("Too many wrong codes. Send a new OTP.", code="otp_locked")

    submitted = re.sub(r"\s+", "", code)
    if not hmac.compare_digest(latest.code.encode(), submitted.encode()):
        latest.failed_attempts += 1
        db.commit()
        logger.info(
            "Wrong OTP for %s (attempt %d)", mask_mobile(mobile), latest.failed_attempts
        )
        if latest.failed_attempts >= settings.otp_max_wrong_attempts:
            raise RateLimitError("Too many wrong codes. Send a new OTP.", code="otp_locked")
        hint = f" In local dev use {DEV_OTP_CODE}." if settings.otp_dev_mode else ""
        raise InputError(f"Wrong OTP.{hint}", code="otp_wrong")

    if not latest.verified:
        latest.verified = True
        db.commit()
    return mobile


def require_verified_mobile(
    db: Session, mobile_raw: str, code: str | None, *, settings: Settings
) -> str:
    """Accept either a correct code now, or a recent successful verification."""
    if code:
        return verify_otp(db, mobile_raw, code, settings=settings)
    mobile = _require_mobile(mobile_raw)
    recent = (
        db.query(OtpChallenge)
        .filter(
            OtpChallenge.mobile == mobile,
            OtpChallenge.verified.is_(True),
            OtpChallenge.created_at > utcnow() - timedelta(minutes=VERIFIED_GRACE_MINUTES),
        )
        .first()
    )
    if recent is None:
        raise InputError("Verify your mobile with the OTP before submitting.", code="otp_not_sent")
    return mobile
