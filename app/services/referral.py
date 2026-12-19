from sqlalchemy.orm import Session

from app.models import Influencer


def resolve_referral(
    db: Session,
    *,
    ref_from_url: str | None = None,
    typed_referral: str | None = None,
) -> dict:
    link_ref = (ref_from_url or "").strip().upper() or None
    typed = (typed_referral or "").strip().upper() or None

    referral_id = link_ref
    referral_conflict = False

    if link_ref and typed and link_ref != typed:
        referral_conflict = True
        referral_id = link_ref
    elif not link_ref and typed:
        referral_id = typed

    influencer = None
    if referral_id:
        influencer = (
            db.query(Influencer)
            .filter(Influencer.referral_id == referral_id, Influencer.active.is_(True))
            .first()
        )

    return {
        "referralId": influencer.referral_id if influencer else referral_id,
        "influencerId": influencer.id if influencer else None,
        "typedReferral": typed,
        "referralConflict": referral_conflict,
    }
