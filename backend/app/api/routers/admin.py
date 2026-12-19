"""Admin JSON API: sign in, sign out, decide manual-review cases."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import client_key, get_db, get_mahadhan_client, get_settings, require_admin_api
from app.clients.mahadhan import MahadhanClient
from app.core.config import Settings
from app.core.security import clear_admin_cookie, set_admin_cookie
from app.schemas.admin import AdminLoginRequest, ReviewRequest, ReviewResponse
from app.schemas.common import OkResponse
from app.services import admin_auth, review

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


@router.post("/login", response_model=OkResponse)
def login(
    body: AdminLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> JSONResponse:
    """Sign in and set the admin session cookie."""
    token = admin_auth.login(db, body.password, client_key=client_key(request), settings=settings)
    response = JSONResponse(OkResponse().model_dump(by_alias=True))
    set_admin_cookie(response, token, settings)
    return response


@router.post("/logout", response_model=OkResponse)
def logout() -> JSONResponse:
    """Clear the admin session cookie."""
    response = JSONResponse(OkResponse().model_dump(by_alias=True))
    clear_admin_cookie(response)
    return response


@router.post(
    "/submissions/{submission_id}/review",
    response_model=ReviewResponse,
    dependencies=[Depends(require_admin_api)],
)
def decide_case(
    submission_id: str,
    body: ReviewRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    mahadhan: MahadhanClient = Depends(get_mahadhan_client),
) -> ReviewResponse:
    """Approve (and credit) or reject a manual-review or credit-failed case."""
    if body.decision == "reject":
        result = review.reject_case(db, submission_id, body.note)
    else:
        result = review.approve_case(
            db, submission_id, body.note, client=mahadhan, settings=settings
        )
    return ReviewResponse(submission=result)
