from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.db import get_db
from app.deps import require_admin_page
from app.models import Influencer, Invoice, LinkClick, OutboundMessage, Submission
from app.services.audit import write_audit
from app.services.auth import (
    clear_admin_session,
    create_admin_session,
    verify_admin_password,
)
from app.templating import render

router = APIRouter()


@router.get("/")
async def home(request: Request):
    return render(request, "home.html")


@router.get("/claim")
async def claim_page(
    request: Request,
    db: Session = Depends(get_db),
    source: str | None = Query(None),
    ref: str | None = Query(None),
    campaign: str | None = Query(None),
):
    source_value = source.strip() if source else None
    ref_code = ref.strip().upper() if ref else None
    campaign_value = campaign.strip() if campaign else None

    influencer = None
    if ref_code:
        influencer = (
            db.query(Influencer)
            .filter(Influencer.referral_id == ref_code, Influencer.active.is_(True))
            .first()
        )

    db.add(
        LinkClick(
            referral_id=ref_code,
            source=source_value,
            campaign_id=campaign_value,
            influencer_id=influencer.id if influencer else None,
            user_agent=request.headers.get("user-agent"),
        )
    )
    db.commit()

    write_audit(
        db,
        action="LINK_OPEN",
        detail=(
            f"source={source_value or 'direct'}; ref={ref_code or 'none'}; "
            f"campaign={campaign_value or 'none'}"
        ),
    )

    return render(
        request,
        "claim.html",
        {
            "source": source_value,
            "ref_code": ref_code,
            "campaign": campaign_value,
            "influencer_name": influencer.name if influencer else None,
        },
    )


@router.get("/admin/login")
async def admin_login_page(request: Request, next: str | None = Query(None)):
    return render(request, "admin_login.html", {"next_path": next or "/admin"})


@router.post("/admin/login")
async def admin_login_form(request: Request):
    form = await request.form()
    password = str(form.get("password") or "")
    next_path = str(form.get("next") or "/admin")
    if not next_path.startswith("/"):
        next_path = "/admin"
    if not verify_admin_password(password):
        return render(
            request,
            "admin_login.html",
            {"next_path": next_path, "error": "Incorrect password."},
        )
    response = RedirectResponse(url=next_path, status_code=302)
    create_admin_session(response)
    return response


@router.post("/admin/logout")
async def admin_logout_form():
    response = RedirectResponse(url="/admin/login", status_code=302)
    clear_admin_session(response)
    return response


@router.get("/admin")
async def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    redirect = require_admin_page(request)
    if redirect:
        return redirect

    submissions = (
        db.query(Submission)
        .options(
            joinedload(Submission.invoice),
            joinedload(Submission.reward),
            joinedload(Submission.influencer),
        )
        .order_by(Submission.created_at.desc())
        .limit(50)
        .all()
    )

    status_counts = dict(
        db.query(Submission.status, func.count(Submission.id)).group_by(Submission.status).all()
    )
    total = sum(status_counts.values())

    influencers = (
        db.query(Influencer)
        .filter(Influencer.active.is_(True))
        .order_by(Influencer.referral_id.asc())
        .all()
    )

    click_counts = dict(
        db.query(LinkClick.referral_id, func.count(LinkClick.id))
        .group_by(LinkClick.referral_id)
        .all()
    )
    submission_counts = dict(
        db.query(Submission.influencer_id, func.count(Submission.id))
        .group_by(Submission.influencer_id)
        .all()
    )
    credited_rows = (
        db.query(
            Submission.referral_id,
            func.count(Submission.id),
            func.coalesce(func.sum(Submission.points_calculated), 0),
        )
        .filter(Submission.status == "CREDITED", Submission.referral_id.isnot(None))
        .group_by(Submission.referral_id)
        .all()
    )
    credited_map = {
        row[0]: {"approved": row[1], "points": int(row[2] or 0)} for row in credited_rows
    }

    outbound = (
        db.query(OutboundMessage)
        .order_by(OutboundMessage.created_at.desc())
        .limit(20)
        .all()
    )

    leaderboard = []
    for influencer in influencers:
        credited = credited_map.get(influencer.referral_id, {"approved": 0, "points": 0})
        leaderboard.append(
            {
                "influencer": influencer,
                "opens": click_counts.get(influencer.referral_id, 0),
                "submissions": submission_counts.get(influencer.id, 0),
                "credited": credited["approved"],
                "points": credited["points"],
            }
        )

    return render(
        request,
        "admin.html",
        {
            "submissions": submissions,
            "total": total,
            "credited": status_counts.get("CREDITED", 0),
            "manual_review": status_counts.get("MANUAL_REVIEW", 0),
            "rejected": status_counts.get("REJECTED", 0),
            "outbound": outbound,
            "leaderboard": leaderboard,
        },
    )


@router.get("/admin/submissions/{submission_id}")
async def admin_submission_detail(
    submission_id: str,
    request: Request,
    db: Session = Depends(get_db),
):
    redirect = require_admin_page(request)
    if redirect:
        return redirect

    submission = (
        db.query(Submission)
        .options(
            joinedload(Submission.invoice).joinedload(Invoice.lines),
            joinedload(Submission.reward),
            joinedload(Submission.influencer),
            joinedload(Submission.audit_events),
        )
        .filter(Submission.id == submission_id)
        .first()
    )
    if not submission:
        return render(request, "not_found.html", status_code=404)

    events = sorted(submission.audit_events, key=lambda event: event.created_at)
    return render(
        request,
        "admin_submission.html",
        {"submission": submission, "events": events},
    )
