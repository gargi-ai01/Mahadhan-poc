import json
import logging
import re
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from sqlalchemy.orm import Session, joinedload

from app.config import ROOT_DIR, claim_url, get_settings
from app.db import get_db
from app.deps import require_admin_api
from app.models import Reward, Submission, utcnow
from app.services.audit import write_audit
from app.services.auth import (
    clear_admin_session,
    create_admin_session,
    verify_admin_password,
)
from app.services.mahadhan import credit_reward_points
from app.services.messaging import (
    enqueue_whatsapp_message,
    reward_credit_message,
    welcome_claim_message,
)
from app.services.otp import (
    assert_mobile_verified,
    is_valid_indian_mobile,
    issue_otp,
    verify_otp,
)
from app.services.submissions import create_submission

logger = logging.getLogger("mahadhan.api")
router = APIRouter()
UPLOADS_DIR = ROOT_DIR / "uploads"


def _json_error(message: str, status_code: int) -> JSONResponse:
    return JSONResponse({"ok": False, "message": message}, status_code=status_code)


@router.post("/api/otp/send")
async def otp_send(request: Request, db: Session = Depends(get_db)):
    try:
        body = await request.json()
        mobile = str(body.get("mobile") or "")
        if len(mobile) < 10 or len(mobile) > 20:
            return _json_error("Could not send OTP.", 400)
        result = await issue_otp(db, mobile)
        debug_code = result.get("debugCode")
        return {
            "ok": True,
            "mobile": result["mobile"],
            "expiresAt": result["expiresAt"],
            "debugCode": debug_code,
            "message": (
                f"Dev OTP is {debug_code}" if debug_code else "OTP sent to your mobile number."
            ),
        }
    except Exception as error:  # noqa: BLE001
        message = str(error) or "Could not send OTP."
        return _json_error(message, 400)


@router.post("/api/otp/verify")
async def otp_verify(request: Request, db: Session = Depends(get_db)):
    try:
        body = await request.json()
        mobile = str(body.get("mobile") or "")
        code = str(body.get("code") or "")
        if len(mobile) < 10 or len(mobile) > 20 or len(code) < 4 or len(code) > 12:
            return _json_error("Could not verify OTP.", 400)
        result = verify_otp(db, mobile, code)
        if not result["ok"]:
            return _json_error(result.get("message") or "Invalid or expired OTP.", 400)
        return {"ok": True, "mobile": result["mobile"]}
    except Exception as error:  # noqa: BLE001
        return _json_error(str(error) or "Could not verify OTP.", 400)


@router.post("/api/claim")
async def claim(
    db: Session = Depends(get_db),
    farmerName: str = Form(""),
    pinCode: str = Form(""),
    mobile: str = Form(""),
    otp: str = Form(""),
    source: str = Form(""),
    ref: str = Form(""),
    campaign: str = Form(""),
    typedReferral: str = Form(""),
    invoice: UploadFile | None = File(None),
):
    try:
        farmer_name = farmerName.strip()
        pin_code = pinCode.strip()
        mobile_value = mobile.strip()
        otp_value = otp.strip()
        source_value = source.strip() or None
        ref_value = ref.strip() or None
        campaign_value = campaign.strip() or None
        typed_referral = typedReferral.strip() or None

        if not farmer_name or not pin_code or not mobile_value:
            return _json_error("Name, phone number and PIN code are required.", 400)
        if not is_valid_indian_mobile(mobile_value):
            return _json_error("Enter a valid 10-digit mobile number.", 400)
        if not re.fullmatch(r"\d{6}", pin_code):
            return _json_error("PIN code must be 6 digits.", 400)
        if invoice is None or not invoice.filename:
            return _json_error("Upload a clear photo or PDF of the invoice.", 400)

        data = await invoice.read()
        if not data:
            return _json_error("Upload a clear photo or PDF of the invoice.", 400)

        settings = get_settings()
        otp_to_use = otp_value
        if not otp_to_use and settings.otp_dev_mode:
            issued = await issue_otp(db, mobile_value)
            otp_to_use = issued.get("debugCode") or "123456"

        if not otp_to_use:
            return _json_error(
                "Mobile OTP is required. Enable OTP_DEV_MODE or send an OTP first.",
                400,
            )

        otp_result = assert_mobile_verified(db, mobile_value, otp_to_use)
        if not otp_result["ok"]:
            return _json_error(
                otp_result.get("message") or "Could not verify this mobile number.",
                400,
            )

        submission = await create_submission(
            db,
            farmer_name=farmer_name,
            pin_code=pin_code,
            mobile=otp_result["mobile"],
            source=source_value,
            ref=ref_value,
            campaign=campaign_value,
            typed_referral=typed_referral,
            file_name=invoice.filename,
            mime_type=invoice.content_type or "application/octet-stream",
            data=data,
        )

        return {
            "ok": True,
            "submission": {
                "id": submission.id,
                "status": submission.status,
                "rejectionReason": submission.rejection_reason,
                "points": submission.points_calculated,
                "transactionId": (
                    submission.reward.transaction_id if submission.reward else None
                ),
                "referralId": submission.referral_id,
                "channel": submission.channel,
                "invoiceNumber": (
                    submission.invoice.invoice_number if submission.invoice else None
                ),
                "confidence": submission.invoice.confidence if submission.invoice else None,
            },
        }
    except Exception as error:  # noqa: BLE001
        logger.exception("Submission failed")
        return _json_error(str(error) or "Submission failed.", 500)


@router.post("/api/admin/login")
async def admin_login(request: Request):
    try:
        body = await request.json()
        password = str(body.get("password") or "")
        if not password:
            return _json_error("Login failed.", 400)
        if not verify_admin_password(password):
            return _json_error("Incorrect password.", 401)
        response = JSONResponse({"ok": True})
        create_admin_session(response)
        return response
    except Exception as error:  # noqa: BLE001
        return _json_error(str(error) or "Login failed.", 400)


@router.post("/api/admin/logout")
async def admin_logout():
    response = JSONResponse({"ok": True})
    clear_admin_session(response)
    return response


@router.post("/api/admin/submissions/{submission_id}/review")
async def admin_review(
    submission_id: str,
    request: Request,
    db: Session = Depends(get_db),
):
    try:
        unauthorized = require_admin_api(request)
        if unauthorized:
            return unauthorized

        body = await request.json()
        decision = body.get("decision")
        note = body.get("note")
        if decision not in {"approve", "reject"}:
            return _json_error("Review failed.", 400)
        if note is not None:
            note = str(note)
            if len(note) > 500:
                return _json_error("Review failed.", 400)

        submission = (
            db.query(Submission)
            .options(joinedload(Submission.reward))
            .filter(Submission.id == submission_id)
            .first()
        )
        if not submission:
            return _json_error("Not found.", 404)
        if submission.status != "MANUAL_REVIEW":
            return _json_error("Only manual-review cases can be decided here.", 400)

        if decision == "reject":
            submission.status = "REJECTED"
            submission.review_note = note or "Rejected by admin."
            submission.rejection_reason = note or "Rejected after manual review."
            submission.updated_at = utcnow()
            if submission.reward:
                submission.reward.status = "BLOCKED"
            db.commit()
            write_audit(
                db,
                submission_id=submission_id,
                action="ADMIN_REJECTED",
                detail=note,
                actor="admin",
            )
            return {
                "ok": True,
                "submission": {
                    "id": submission.id,
                    "status": submission.status,
                    "reviewNote": submission.review_note,
                },
            }

        points = submission.points_calculated or 0
        credit = await credit_reward_points(
            mobile=submission.mobile, points=points, submission_id=submission_id
        )
        if submission.reward:
            submission.reward.points = points
            submission.reward.status = "CREDITED"
            submission.reward.transaction_id = credit["transactionId"]
            submission.reward.credited_at = utcnow()
        else:
            db.add(
                Reward(
                    submission_id=submission_id,
                    points=points,
                    status="CREDITED",
                    transaction_id=credit["transactionId"],
                    credited_at=utcnow(),
                )
            )
        submission.status = "CREDITED"
        submission.review_note = note or "Approved by admin."
        submission.rejection_reason = None
        submission.updated_at = utcnow()
        db.commit()

        write_audit(
            db,
            submission_id=submission_id,
            action="ADMIN_APPROVED",
            detail=f"points={points}; txn={credit['transactionId']}",
            actor="admin",
        )
        enqueue_whatsapp_message(
            db,
            to_mobile=submission.mobile,
            template_key="reward_credit",
            body=reward_credit_message(
                points=points, transaction_id=credit["transactionId"]
            ),
            submission_id=submission_id,
        )
        return {
            "ok": True,
            "submission": {
                "id": submission.id,
                "status": submission.status,
                "transactionId": credit["transactionId"],
            },
        }
    except Exception as error:  # noqa: BLE001
        return _json_error(str(error) or "Review failed.", 400)


@router.get("/api/uploads/{file_name:path}")
async def serve_upload(file_name: str):
    if ".." in file_name or file_name.startswith("/") or "\\" in file_name:
        return JSONResponse({"ok": False}, status_code=400)
    absolute = UPLOADS_DIR / file_name
    try:
        absolute.resolve().relative_to(UPLOADS_DIR.resolve())
    except ValueError:
        return JSONResponse({"ok": False}, status_code=400)
    if not absolute.is_file():
        return JSONResponse({"ok": False, "message": "File not found."}, status_code=404)

    ext = Path(file_name).suffix.lower()
    media_type = {
        ".pdf": "application/pdf",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }.get(ext, "image/jpeg")
    return FileResponse(
        absolute,
        media_type=media_type,
        headers={"Cache-Control": "private, max-age=3600"},
    )


@router.get("/api/whatsapp/webhook")
async def whatsapp_verify(request: Request):
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")
    settings = get_settings()
    if mode == "subscribe" and token == settings.whatsapp_verify_token and challenge:
        return PlainTextResponse(challenge, status_code=200)
    return JSONResponse({"ok": False}, status_code=403)


@router.post("/api/whatsapp/webhook")
async def whatsapp_incoming(request: Request, db: Session = Depends(get_db)):
    try:
        body = await request.json()
    except json.JSONDecodeError:
        body = None

    replies = []
    entries = (body or {}).get("entry") or []
    for entry in entries:
        for change in entry.get("changes") or []:
            messages = ((change or {}).get("value") or {}).get("messages") or []
            for message in messages:
                text = ((message.get("text") or {}).get("body") or "").strip().lower()
                sender = message.get("from")
                if not sender or not text:
                    continue
                if text in {"hi", "hello", "hii"}:
                    link = claim_url(source="whatsapp")
                    reply = welcome_claim_message(link)
                    logged = enqueue_whatsapp_message(
                        db,
                        to_mobile=sender,
                        template_key="welcome_claim_link",
                        body=reply,
                    )
                    replies.append(
                        {
                            "to": sender,
                            "text": reply,
                            "link": link,
                            "messageId": logged.id,
                        }
                    )
    return {"ok": True, "replies": replies}
