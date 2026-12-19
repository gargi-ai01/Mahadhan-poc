"""Mobile OTP endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_settings, get_sms_client
from app.clients.sms import SmsClient
from app.core.config import Settings
from app.schemas.otp import OtpSendRequest, OtpSendResponse, OtpVerifyRequest, OtpVerifyResponse
from app.services import otp

router = APIRouter(prefix="/api/v1/otp", tags=["otp"])


@router.post("/send", response_model=OtpSendResponse)
def send_otp(
    body: OtpSendRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    sms: SmsClient = Depends(get_sms_client),
) -> OtpSendResponse:
    """Send a one-time code to the farmer's mobile."""
    issued = otp.issue_otp(db, body.mobile, settings=settings, sms=sms)
    return OtpSendResponse(
        mobile=issued.mobile,
        expires_at=issued.expires_at,
        debug_code=issued.debug_code,
        message=(
            f"Dev OTP is {issued.debug_code}" if issued.debug_code
            else "OTP sent to your mobile number."
        ),
    )


@router.post("/verify", response_model=OtpVerifyResponse)
def verify_otp(
    body: OtpVerifyRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> OtpVerifyResponse:
    """Check a one-time code."""
    mobile = otp.verify_otp(db, body.mobile, body.code, settings=settings)
    return OtpVerifyResponse(mobile=mobile)
