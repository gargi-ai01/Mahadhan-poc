"""
Module: app.services.referral
Purpose: Resolve which influencer a claim belongs to. The link's ref wins over a
typed code; a disagreement is recorded as a conflict (PRD §4).
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models import Influencer


@dataclass(frozen=True)
class ReferralResult:
    referral_id: str | None
    influencer_id: str | None
    typed_referral: str | None
    conflict: bool


def find_active_influencer(db: Session, referral_id: str) -> Influencer | None:
    return (
        db.query(Influencer)
        .filter(Influencer.referral_id == referral_id, Influencer.active.is_(True), Influencer.deleted_at.is_(None))
        .first()
    )


def resolve_referral(
    db: Session, *, ref_from_url: str | None, typed_referral: str | None
) -> ReferralResult:
    link_ref = (ref_from_url or "").strip().upper() or None
    typed = (typed_referral or "").strip().upper() or None
    referral_id = link_ref or typed
    influencer = find_active_influencer(db, referral_id) if referral_id else None
    return ReferralResult(
        referral_id=referral_id,
        influencer_id=influencer.id if influencer else None,
        typed_referral=typed,
        conflict=bool(link_ref and typed and link_ref != typed),
    )
