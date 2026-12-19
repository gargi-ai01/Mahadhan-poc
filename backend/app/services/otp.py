import re
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import OtpChallenge, utcnow
from app.services.sms import send_otp_sms

_INDIAN_MOBILE = re.compile(r"^[6-9]\d{9}$")


def normalize_mobile(mobile: str) -> str:
    return re.sub(r"\D", "", mobile)[-10:]


def is_valid_indian_mobile(mobile: str) -> bool:
    return bool(_INDIAN_MOBILE.match(normalize_mobile(mobile)))


async def issue_otp(db: Session, mobile_raw: str) -> dict[str, Any]:
    mobile = normalize_mobile(mobile_raw)
    if not is_valid_indian_mobile(mobile):
        raise ValueError("Enter a valid 10-digit mobile number.")

    since = utcnow() - timedelta(minutes=10)
    recent_count = (
        db.query(OtpChallenge)
        .filter(OtpChallenge.mobile == mobile, OtpChallenge.created_at > since)
        .count()
    )
    if recent_count >= 5:
        raise ValueError("Too many OTP requests. Wait a few minutes and try again.")

    settings = get_settings()
    if settings.otp_dev_mode:
        code = "123456"
    else:
        import random

        code = str(random.randint(100000, 999999))

    expires_at = utcnow() + timedelta(minutes=10)
    db.add(OtpChallenge(mobile=mobile, code=code, expires_at=expires_at))
    db.commit()

    sms = await send_otp_sms(mobile=mobile, code=code)
    if not sms.get("ok"):
        raise ValueError(sms.get("error") or "Could not send OTP SMS.")

    result: dict[str, Any] = {
        "mobile": mobile,
        "expiresAt": expires_at.replace(tzinfo=timezone.utc).isoformat(),
        "provider": sms.get("provider"),
    }
    if settings.otp_dev_mode:
        result["debugCode"] = code
    return result


def verify_otp(db: Session, mobile_raw: str, code: str) -> dict[str, Any]:
    mobile = normalize_mobile(mobile_raw)
    normalized_code = re.sub(r"\s+", "", code).strip()

    latest = (
        db.query(OtpChallenge)
        .filter(OtpChallenge.mobile == mobile)
        .order_by(OtpChallenge.created_at.desc())
        .first()
    )

    if not latest:
        return {
            "ok": False,
            "mobile": mobile,
            "message": "Send OTP first, then enter the code.",
        }

    if latest.expires_at <= utcnow():
        return {
            "ok": False,
            "mobile": mobile,
            "message": "OTP expired. Click Send OTP again.",
        }

    if latest.code != normalized_code:
        settings = get_settings()
        return {
            "ok": False,
            "mobile": mobile,
            "message": (
                "Wrong OTP. In local dev use 123456."
                if settings.otp_dev_mode
                else "Invalid OTP."
            ),
        }

    if not latest.verified:
        latest.verified = True
        db.commit()

    return {"ok": True, "mobile": mobile, "message": "Mobile verified."}


def assert_mobile_verified(
    db: Session, mobile_raw: str, code: str | None = None
) -> dict[str, Any]:
    mobile = normalize_mobile(mobile_raw)

    if code:
        by_code = verify_otp(db, mobile, code)
        if by_code["ok"]:
            return by_code

    recent = (
        db.query(OtpChallenge)
        .filter(
            OtpChallenge.mobile == mobile,
            OtpChallenge.verified.is_(True),
            OtpChallenge.created_at > utcnow() - timedelta(minutes=15),
        )
        .order_by(OtpChallenge.created_at.desc())
        .first()
    )

    if not recent:
        return {
            "ok": False,
            "mobile": mobile,
            "message": "Verify your mobile with a valid OTP before submitting.",
        }

    return {"ok": True, "mobile": mobile, "message": "Mobile verified."}
