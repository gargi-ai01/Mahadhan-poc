"""Admin JSON API: sign in, sign out, decide or delete claims, add influencers."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session

from app.api.deps import (
    client_key,
    get_db,
    get_mahadhan_client,
    get_report_filters,
    get_settings,
    require_admin_api,
)
from app.clients.mahadhan import MahadhanClient
from app.core.config import Settings
from app.core.security import clear_admin_cookie, set_admin_cookie
from app.schemas.admin import (
    AdminLoginRequest,
    CorrectionRequest,
    InfluencerCreateRequest,
    InfluencerItem,
    InfluencerResponse,
    InfluencerUpdateRequest,
    ProductCreateRequest,
    ProductUpdateRequest,
    ReviewRequest,
    ReviewResponse,
)
from app.schemas.common import OkResponse
from app.services import admin_auth, corrections, deletion, influencers, links, products, reports, review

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


@router.delete(
    "/submissions/{submission_id}",
    response_model=OkResponse,
    dependencies=[Depends(require_admin_api)],
)
def delete_claim(
    submission_id: str,
    db: Session = Depends(get_db),
    mahadhan: MahadhanClient = Depends(get_mahadhan_client),
) -> OkResponse:
    """Move a claim to the recycle bin and take its credited points back."""
    deletion.trash_claim(db, submission_id, client=mahadhan, actor=review.ADMIN_ACTOR)
    return OkResponse()


@router.post(
    "/submissions/{submission_id}/restore",
    response_model=ReviewResponse,
    dependencies=[Depends(require_admin_api)],
)
def restore_claim(
    submission_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    mahadhan: MahadhanClient = Depends(get_mahadhan_client),
) -> ReviewResponse:
    """Bring a claim back from the recycle bin and credit its points again."""
    submission = deletion.restore_claim(
        db, submission_id, client=mahadhan, settings=settings, actor=review.ADMIN_ACTOR
    )
    return ReviewResponse(submission=review.to_result(submission))


@router.delete(
    "/submissions/{submission_id}/permanent",
    response_model=OkResponse,
    dependencies=[Depends(require_admin_api)],
)
def purge_claim(
    submission_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> OkResponse:
    """Permanently delete a claim that is in the recycle bin, with its bill file."""
    deletion.purge_claim(db, submission_id, settings=settings, actor=review.ADMIN_ACTOR)
    return OkResponse()


@router.post(
    "/influencers",
    response_model=InfluencerResponse,
    status_code=201,
    dependencies=[Depends(require_admin_api)],
)
def add_influencer(
    body: InfluencerCreateRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> InfluencerResponse:
    """Add an influencer and return their unique claim link."""
    influencer = influencers.create_influencer(db, body.name, actor=review.ADMIN_ACTOR)
    return InfluencerResponse(
        influencer=InfluencerItem(
            referral_id=influencer.referral_id,
            name=influencer.name,
            link=links.claim_url(settings, ref=influencer.referral_id),
        )
    )


@router.patch(
    "/influencers/{influencer_id}",
    response_model=OkResponse,
    dependencies=[Depends(require_admin_api)],
)
def update_influencer(
    influencer_id: str, body: InfluencerUpdateRequest, db: Session = Depends(get_db)
) -> OkResponse:
    """Rename an influencer, or pause and resume their link."""
    influencers.update_influencer(
        db, influencer_id, name=body.name, active=body.active, actor=review.ADMIN_ACTOR
    )
    return OkResponse()


@router.delete(
    "/influencers/{influencer_id}",
    response_model=OkResponse,
    dependencies=[Depends(require_admin_api)],
)
def delete_influencer(influencer_id: str, db: Session = Depends(get_db)) -> OkResponse:
    """Move an influencer to the recycle bin."""
    influencers.trash_influencer(db, influencer_id, actor=review.ADMIN_ACTOR)
    return OkResponse()


@router.post(
    "/influencers/{influencer_id}/restore",
    response_model=OkResponse,
    dependencies=[Depends(require_admin_api)],
)
def restore_influencer(influencer_id: str, db: Session = Depends(get_db)) -> OkResponse:
    """Bring an influencer back from the recycle bin."""
    influencers.restore_influencer(db, influencer_id, actor=review.ADMIN_ACTOR)
    return OkResponse()


@router.get(
    "/influencers/{influencer_id}/qr.png",
    response_class=Response,
    response_model=None,  # binary file, no JSON model
    dependencies=[Depends(require_admin_api)],
)
def influencer_qr(
    influencer_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    """Download a printable QR code of an influencer's claim link."""
    influencer = influencers.get_influencer(db, influencer_id)
    link = links.claim_url(settings, source="qr", ref=influencer.referral_id)
    return Response(
        influencers.qr_png(link),
        media_type="image/png",
        headers={"Content-Disposition": f'attachment; filename="{influencer.referral_id}-qr.png"'},
    )


@router.put(
    "/submissions/{submission_id}/invoice",
    response_model=ReviewResponse,
    dependencies=[Depends(require_admin_api)],
)
def correct_invoice(
    submission_id: str, body: CorrectionRequest, db: Session = Depends(get_db)
) -> ReviewResponse:
    """Correct what the AI read from a bill and recalculate the points."""
    submission = corrections.correct_invoice(db, submission_id, body, actor=review.ADMIN_ACTOR)
    return ReviewResponse(submission=review.to_result(submission))


@router.post(
    "/products",
    response_model=OkResponse,
    status_code=201,
    dependencies=[Depends(require_admin_api)],
)
def add_product(body: ProductCreateRequest, db: Session = Depends(get_db)) -> OkResponse:
    """Add an eligible product and its points."""
    products.create_product(db, **body.model_dump(), actor=review.ADMIN_ACTOR)
    return OkResponse()


@router.patch(
    "/products/{product_id}",
    response_model=OkResponse,
    dependencies=[Depends(require_admin_api)],
)
def update_product(
    product_id: str, body: ProductUpdateRequest, db: Session = Depends(get_db)
) -> OkResponse:
    """Edit a product, or switch it on or off."""
    products.update_product(db, product_id, **body.model_dump(), actor=review.ADMIN_ACTOR)
    return OkResponse()


@router.get(
    "/reports/claims.xlsx",
    response_class=Response,
    response_model=None,  # binary file, no JSON model
    dependencies=[Depends(require_admin_api)],
)
def export_claims(
    raw_filters: dict[str, str] = Depends(get_report_filters), db: Session = Depends(get_db)
) -> Response:
    """Download the filtered claims as an Excel file."""
    content = reports.export_xlsx(
        db, reports.parse_filters(**raw_filters), actor=review.ADMIN_ACTOR
    )
    return Response(
        content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="mahadhan-claims.xlsx"',
            "Cache-Control": "private, no-store",
        },
    )
