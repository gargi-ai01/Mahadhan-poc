"""
Module: app.services.links
Purpose: Build claim links and record each claim-page open for attribution.
"""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlencode, urlsplit

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import LinkClick
from app.services.audit import write_audit
from app.services.referral import find_active_influencer

USER_AGENT_MAX = 300


@dataclass(frozen=True)
class ClaimPageContext:
    source: str | None
    ref_code: str | None
    campaign: str | None
    influencer_name: str | None


def claim_url(
    settings: Settings,
    *,
    source: str | None = None,
    ref: str | None = None,
    campaign: str | None = None,
) -> str:
    params = {key: value for key, value in (("source", source), ("ref", ref), ("campaign", campaign)) if value}
    url = f"{settings.app_base_url.rstrip('/')}/claim"
    return f"{url}?{urlencode(params)}" if params else url


def is_local_link(settings: Settings) -> bool:
    """True while claim links only open on this computer."""
    return urlsplit(settings.app_base_url).hostname in {"localhost", "127.0.0.1", None}


def open_claim_page(
    db: Session,
    *,
    source: str | None,
    ref: str | None,
    campaign: str | None,
    user_agent: str | None,
    count_open: bool = True,
) -> ClaimPageContext:
    """Resolve who sent the visitor, and count the open unless it is a page reload
    caused by switching language."""
    source_value = (source or "").strip() or None
    ref_code = (ref or "").strip().upper() or None
    campaign_value = (campaign or "").strip() or None
    influencer = find_active_influencer(db, ref_code) if ref_code else None

    if count_open:
        db.add(
            LinkClick(
                referral_id=ref_code,
                source=source_value,
                campaign_id=campaign_value,
                influencer_id=influencer.id if influencer else None,
                user_agent=(user_agent or "")[:USER_AGENT_MAX] or None,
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
    return ClaimPageContext(
        source=source_value,
        ref_code=ref_code,
        campaign=campaign_value,
        influencer_name=influencer.name if influencer else None,
    )
