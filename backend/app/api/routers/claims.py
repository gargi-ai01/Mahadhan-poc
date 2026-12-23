"""Farmer claim submission."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_claim_dependencies, get_db, get_settings
from app.core.config import Settings
from app.core.errors import InputError, PayloadTooLargeError
from app.schemas.claims import (
    MOBILE_MAX,
    NAME_MAX,
    OTP_MAX,
    PIN_LENGTH,
    TAG_MAX,
    ClaimInput,
    ClaimResponse,
    ClaimStatusResponse,
)
from app.schemas.otp import OtpVerifyRequest
from app.services import otp
from app.services.claims import (
    ClaimDependencies,
    InvoiceUpload,
    list_claims_for_mobile,
    submit_claim,
    to_claim_result,
    to_claim_status_item,
)

router = APIRouter(prefix="/api/v1", tags=["claims"])


def _optional(value: str) -> str | None:
    return value.strip() or None


@router.post("/claims", response_model=ClaimResponse)
def create_claim(
    farmer_name: str = Form("", alias="farmerName", max_length=NAME_MAX),
    pin_code: str = Form("", alias="pinCode", max_length=PIN_LENGTH),
    mobile: str = Form("", max_length=MOBILE_MAX),
    otp: str = Form("", max_length=OTP_MAX),
    source: str = Form("", max_length=TAG_MAX),
    ref: str = Form("", max_length=TAG_MAX),
    campaign: str = Form("", max_length=TAG_MAX),
    typed_referral: str = Form("", alias="typedReferral", max_length=TAG_MAX),
    invoice: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    deps: ClaimDependencies = Depends(get_claim_dependencies),
) -> ClaimResponse:
    """Submit an invoice claim: accept mobile, read the invoice, decide, credit."""
    if invoice is None or not invoice.filename:
        raise InputError("Upload a clear photo or PDF of the invoice.", code="file_required")
    limit = deps.settings.max_upload_bytes
    data = invoice.file.read(limit + 1)
    if len(data) > limit:
        raise PayloadTooLargeError(f"Invoice file must be under {limit // (1024 * 1024)} MB.")

    claim = ClaimInput(
        farmer_name=farmer_name.strip(),
        pin_code=pin_code.strip(),
        mobile=mobile.strip(),
        otp=_optional(otp),
        source=_optional(source),
        ref=_optional(ref),
        campaign=_optional(campaign),
        typed_referral=_optional(typed_referral),
    )
    upload = InvoiceUpload(data=data, file_name=invoice.filename, content_type=invoice.content_type)
    submission = submit_claim(db, claim, upload, deps)
    return ClaimResponse(submission=to_claim_result(submission))


@router.post("/claims/status", response_model=ClaimStatusResponse)
def check_claim_status(
    body: OtpVerifyRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ClaimStatusResponse:
    """Verify mobile OTP and return all invoice claims for that mobile."""
    mobile = otp.verify_otp(db, body.mobile, body.code, settings=settings)
    submissions = list_claims_for_mobile(db, mobile)
    return ClaimStatusResponse(
        mobile=mobile,
        claims=[to_claim_status_item(sub) for sub in submissions],
    )
