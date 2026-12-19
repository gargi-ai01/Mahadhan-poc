"""
Module: app.services.links
Purpose: Build claim links and record each claim-page open for attribution.
"""
from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlencode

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


def record_link_open(
    db: Session,
    *,
    source: str | None,
    ref: str | None,
    campaign: str | None,
    user_agent: str | None,
) -> ClaimPageContext:
    source_value = (source or "").strip() or None
    ref_code = (ref or "").strip().upper() or None
    campaign_value = (campaign or "").strip() or None
    influencer = find_active_influencer(db, ref_code) if ref_code else None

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
