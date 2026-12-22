"""Server-rendered HTML pages (templates live in frontend/templates)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy.orm import Session

from app.api.deps import client_key, get_db, get_settings, require_admin_page
from app.core.config import Settings
from app.core.errors import AuthError, RateLimitError
from app.core.security import clear_admin_cookie, safe_admin_path, set_admin_cookie
from app.core.templating import render
from app.schemas.claims import TAG_MAX
from app.services import admin_auth, dashboard, links

router = APIRouter(include_in_schema=False)

# HTML routes return rendered templates, so they declare response_class instead of a JSON model.


@router.get("/", response_class=HTMLResponse)
def home(request: Request) -> Response:
    """Landing page with demo links."""
    return render(request, "home.html")


@router.get("/status", response_class=HTMLResponse)
def status_page(request: Request) -> Response:
    """Farmer claim status lookup page (mobile + OTP)."""
    return render(request, "status.html")


@router.get("/claim", response_class=HTMLResponse)
def claim_page(
    request: Request,
    source: str | None = Query(None, max_length=TAG_MAX),
    ref: str | None = Query(None, max_length=TAG_MAX),
    campaign: str | None = Query(None, max_length=TAG_MAX),
    db: Session = Depends(get_db),
) -> Response:
    """The one claim page for every channel; records the link open."""
    context = links.record_link_open(
        db, source=source, ref=ref, campaign=campaign,
        user_agent=request.headers.get("user-agent"),
    )
    return render(request, "claim.html", {"page": context})


@router.get("/admin/login", response_class=HTMLResponse)
def admin_login_page(
    request: Request,
    next: str | None = Query(None, max_length=200),  # noqa: A002  (public query name)
    settings: Settings = Depends(get_settings),
) -> Response:
    """Admin sign-in form."""
    return render(
        request,
        "admin_login.html",
        {"next_path": safe_admin_path(next), "show_dev_hint": not settings.is_production},
    )


@router.post("/admin/login", response_class=HTMLResponse)
def admin_login_submit(
    request: Request,
    password: str = Form("", max_length=200),
    next_path: str = Form("/admin", alias="next", max_length=200),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    """Sign in from the HTML form, then go back to the requested admin page."""
    target = safe_admin_path(next_path)
    try:
        token = admin_auth.login(db, password, client_key=client_key(request), settings=settings)
    except (AuthError, RateLimitError) as error:
        return render(
            request,
            "admin_login.html",
            {
                "next_path": target,
                "error": error.message,
                "show_dev_hint": not settings.is_production,
            },
            status_code=error.status_code,
        )
    response = RedirectResponse(url=target, status_code=303)
    set_admin_cookie(response, token, settings)
    return response


@router.post("/admin/logout")
def admin_logout() -> RedirectResponse:
    """Sign out from the HTML form."""
    response = RedirectResponse(url="/admin/login", status_code=303)
    clear_admin_cookie(response)
    return response


@router.get("/admin", response_class=HTMLResponse, dependencies=[Depends(require_admin_page)])
def admin_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    """Pipeline, farmers, purchases, rewards, exceptions, and influencer rank."""
    return render(request, "admin.html", {"d": dashboard.build_dashboard(db, settings)})


@router.get(
    "/admin/submissions/{submission_id}",
    response_class=HTMLResponse,
    dependencies=[Depends(require_admin_page)],
)
def admin_submission_detail(
    request: Request,
    submission_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    """One case: invoice, extracted lines, decision controls, audit trail."""
    case = dashboard.load_case(db, submission_id)
    if case is None:
        return render(request, "not_found.html", status_code=404)
    submission, events = case
    return render(
        request,
        "admin_submission.html",
        {
            "submission": submission,
            "events": events,
            "threshold": settings.ai_confidence_threshold,
        },
    )
