"""Server-rendered HTML pages (templates live in frontend/templates)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy.orm import Session

from app.api.deps import client_key, get_db, get_report_filters, get_settings, require_admin_page
from app.core.config import Settings
from app.core import i18n
from app.core.errors import AuthError, InputError, RateLimitError
from app.core.security import clear_admin_cookie, safe_admin_path, set_admin_cookie
from app.core.templating import render, render_farmer
from app.schemas.claims import TAG_MAX
from app.services import admin_auth, corrections, dashboard, links, products, reports
from app.services.validation import DEFAULT_POINTS_PER_UNIT

router = APIRouter(include_in_schema=False)

# HTML routes return rendered templates, so they declare response_class instead of a JSON model.


@router.get("/", response_class=HTMLResponse)
def home(request: Request) -> Response:
    """Landing page with demo links."""
    return render_farmer(request, "home.html")


@router.get("/status", response_class=HTMLResponse)
def status_page(request: Request) -> Response:
    """Farmer claim status lookup page (mobile + OTP)."""
    return render_farmer(request, "status.html")


@router.get("/language", response_class=RedirectResponse)
def switch_language(
    to: str = Query(max_length=5), next_path: str = Query("/", alias="next", max_length=500)
) -> RedirectResponse:
    """Remember the farmer's language and return to the page they were on."""
    response = RedirectResponse(i18n.safe_farmer_path(next_path), status_code=303)
    if to in i18n.LANGUAGES:
        response.set_cookie(
            i18n.LANGUAGE_COOKIE, to, max_age=i18n.LANGUAGE_COOKIE_SECONDS, samesite="lax"
        )
        response.set_cookie(i18n.SWITCHED_COOKIE, "1", max_age=10, samesite="lax", httponly=True)
    return response


@router.get("/claim", response_class=HTMLResponse)
def claim_page(
    request: Request,
    source: str | None = Query(None, max_length=TAG_MAX),
    ref: str | None = Query(None, max_length=TAG_MAX),
    campaign: str | None = Query(None, max_length=TAG_MAX),
    db: Session = Depends(get_db),
) -> Response:
    """The one claim page for every channel; records the link open."""
    switched = i18n.SWITCHED_COOKIE in request.cookies
    context = links.open_claim_page(
        db, source=source, ref=ref, campaign=campaign,
        user_agent=request.headers.get("user-agent"), count_open=not switched,
    )
    response = render_farmer(request, "claim.html", {"page": context})
    if switched:
        response.delete_cookie(i18n.SWITCHED_COOKIE)
    return response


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
    return render(
        request,
        "admin.html",
        {
            "d": dashboard.build_dashboard(db, settings),
            "links_are_local": links.is_local_link(settings),
            "default_points": DEFAULT_POINTS_PER_UNIT,
        },
    )


@router.get(
    "/admin/reports", response_class=HTMLResponse, dependencies=[Depends(require_admin_page)]
)
def admin_reports(
    request: Request,
    raw_filters: dict[str, str] = Depends(get_report_filters),
    db: Session = Depends(get_db),
) -> Response:
    """Filter claims, see totals, and download them as Excel."""
    context: dict[str, object] = {
        "filters": raw_filters, "choices": reports.filter_choices(db),
        "query": request.url.query, "preview_rows": reports.PREVIEW_ROWS,
    }
    try:
        filters = reports.parse_filters(**raw_filters)
    except InputError as error:
        return render(
            request, "admin_reports.html", {**context, "error": error.message}, status_code=422
        )
    context |= {"summary": reports.summarise(db, filters), "rows": reports.preview(db, filters)}
    return render(request, "admin_reports.html", context)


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
            "reading": corrections.current_reading(submission.invoice) if submission.invoice else None,
            "products": products.list_products(db),
            "default_points": DEFAULT_POINTS_PER_UNIT,
        },
    )
