"""
Module: app.services.dashboard
Purpose: Read-only figures for the admin dashboard (PRD §7-8).
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import and_, distinct, func
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings
from app.models import (
    AuditEvent,
    Influencer,
    Invoice,
    InvoiceLine,
    LinkClick,
    OutboundMessage,
    Product,
    Reward,
    RewardStatus,
    Submission,
    SubmissionStatus,
)
from app.models.submission import DECIDABLE_STATUSES
from app.services.products import list_products

RECENT_SUBMISSIONS = 50
RECENT_MESSAGES = 20
TOP_PIN_CODES = 8

# Claims in the recycle bin are left out of every list and figure.
_LIVE = Submission.deleted_at.is_(None)


@dataclass(frozen=True)
class LeaderboardRow:
    id: str
    referral_id: str
    name: str
    active: bool
    opens: int
    submissions: int
    credited: int
    unique_farmers: int
    invoice_value: float
    points: int


@dataclass(frozen=True)
class DashboardData:
    status_counts: dict[str, int]
    total: int
    unique_farmers: int
    repeat_farmers: int
    top_pin_codes: list[tuple[str, int]]
    credited_invoice_value: float
    product_mix: list[tuple[str, float, float]]  # sku, quantity, value
    points_by_reward_status: dict[str, int]
    duplicates: int
    low_confidence: int
    fraud_flagged: int
    avg_confidence: float | None
    queue_invoice_value: float
    leaderboard: list[LeaderboardRow]
    queue: list[Submission]  # cases waiting for an admin, oldest first
    submissions: list[Submission]
    outbound: list[OutboundMessage]
    products: list[Product]
    trashed_claims: list[Submission]
    trashed_influencers: list[Influencer]


def _farmer_figures(db: Session) -> tuple[int, int, list[tuple[str, int]]]:
    per_mobile = (
        db.query(Submission.mobile, func.count(Submission.id).label("n"))
        .filter(_LIVE)
        .group_by(Submission.mobile)
        .subquery()
    )
    unique = db.query(func.count()).select_from(per_mobile).scalar() or 0
    repeat = db.query(func.count()).select_from(per_mobile).filter(per_mobile.c.n > 1).scalar() or 0
    pins = (
        db.query(Submission.pin_code, func.count(distinct(Submission.mobile)))
        .filter(_LIVE)
        .group_by(Submission.pin_code)
        .order_by(func.count(distinct(Submission.mobile)).desc())
        .limit(TOP_PIN_CODES)
        .all()
    )
    return unique, repeat, [(pin, count) for pin, count in pins]


def _purchase_figures(db: Session) -> tuple[float, list[tuple[str, float, float]]]:
    credited = and_(Submission.status == SubmissionStatus.CREDITED, _LIVE)
    value = (
        db.query(func.coalesce(func.sum(Invoice.amount), 0)).join(Submission).filter(credited).scalar()
    )
    mix = (
        db.query(
            InvoiceLine.matched_sku,
            func.coalesce(func.sum(InvoiceLine.quantity), 0),
            func.coalesce(func.sum(InvoiceLine.amount), 0),
        )
        .join(Invoice)
        .join(Submission)
        .filter(credited, InvoiceLine.eligible.is_(True))
        .group_by(InvoiceLine.matched_sku)
        .order_by(func.sum(InvoiceLine.amount).desc())
        .all()
    )
    return float(value or 0), [(sku, float(qty), float(amount)) for sku, qty, amount in mix]


def _exception_figures(db: Session, settings: Settings) -> tuple[int, int, int]:
    duplicates = (
        db.query(func.count(Invoice.id))
        .join(Submission)
        .filter(Invoice.duplicate_of_id.isnot(None), _LIVE)
        .scalar()
    )
    low_confidence = (
        db.query(func.count(Invoice.id))
        .join(Submission)
        .filter(Invoice.confidence < settings.ai_confidence_threshold, _LIVE)
        .scalar()
    )
    flagged = (
        db.query(func.count(distinct(AuditEvent.submission_id)))
        .join(Submission)
        .filter(AuditEvent.action == "FRAUD_SIGNALS", _LIVE)
        .scalar()
    )
    return duplicates or 0, low_confidence or 0, flagged or 0


def _leaderboard(db: Session) -> list[LeaderboardRow]:
    opens = dict(
        db.query(LinkClick.influencer_id, func.count(LinkClick.id))
        .filter(LinkClick.influencer_id.isnot(None))
        .group_by(LinkClick.influencer_id)
        .all()
    )
    submitted = {
        row[0]: row[1:]
        for row in db.query(
            Submission.influencer_id,
            func.count(Submission.id),
            func.count(distinct(Submission.mobile)),
        )
        .filter(Submission.influencer_id.isnot(None), _LIVE)
        .group_by(Submission.influencer_id)
        .all()
    }
    credited = {
        row[0]: row[1:]
        for row in db.query(
            Submission.influencer_id,
            func.count(Submission.id),
            func.coalesce(func.sum(Submission.points_calculated), 0),
            func.coalesce(func.sum(Invoice.amount), 0),
        )
        .outerjoin(Invoice)
        .filter(
            Submission.influencer_id.isnot(None),
            Submission.status == SubmissionStatus.CREDITED,
            _LIVE,
        )
        .group_by(Submission.influencer_id)
        .all()
    }
    rows = []
    for influencer in db.query(Influencer).filter(Influencer.deleted_at.is_(None)).all():
        count, farmers = submitted.get(influencer.id, (0, 0))
        approved, points, value = credited.get(influencer.id, (0, 0, 0))
        rows.append(
            LeaderboardRow(
                id=influencer.id,
                referral_id=influencer.referral_id,
                name=influencer.name,
                active=influencer.active,
                opens=opens.get(influencer.id, 0),
                submissions=count,
                credited=approved,
                unique_farmers=farmers,
                invoice_value=float(value),
                points=int(points),
            )
        )
    rows.sort(key=lambda row: (-row.points, -row.credited, -row.submissions, row.referral_id))
    return rows


def build_dashboard(db: Session, settings: Settings) -> DashboardData:
    status_counts = dict(
        db.query(Submission.status, func.count(Submission.id))
        .filter(_LIVE)
        .group_by(Submission.status)
        .all()
    )
    points_by_status = {
        status: int(points)
        for status, points in db.query(Reward.status, func.coalesce(func.sum(Reward.points), 0))
        .join(Submission)
        .filter(_LIVE)
        .group_by(Reward.status)
        .all()
    }
    unique, repeat, pins = _farmer_figures(db)
    value, mix = _purchase_figures(db)
    duplicates, low_confidence, flagged = _exception_figures(db, settings)
    queue = (
        db.query(Submission)
        .options(joinedload(Submission.invoice))
        .filter(Submission.status.in_([status.value for status in DECIDABLE_STATUSES]), _LIVE)
        .order_by(Submission.created_at.asc())
        .limit(RECENT_SUBMISSIONS)
        .all()
    )
    submissions = (
        db.query(Submission)
        .options(joinedload(Submission.invoice), joinedload(Submission.reward))
        .filter(_LIVE)
        .order_by(Submission.created_at.desc())
        .limit(RECENT_SUBMISSIONS)
        .all()
    )
    outbound = (
        db.query(OutboundMessage).order_by(OutboundMessage.created_at.desc()).limit(RECENT_MESSAGES).all()
    )
    trashed_claims = (
        db.query(Submission)
        .options(joinedload(Submission.invoice), joinedload(Submission.reward))
        .filter(Submission.deleted_at.isnot(None))
        .order_by(Submission.deleted_at.desc())
        .all()
    )
    trashed_influencers = (
        db.query(Influencer)
        .filter(Influencer.deleted_at.isnot(None))
        .order_by(Influencer.deleted_at.desc())
        .all()
    )
    avg_confidence = (
        db.query(func.avg(Invoice.confidence))
        .join(Submission)
        .filter(Invoice.confidence.isnot(None), _LIVE)
        .scalar()
    )
    queue_invoice_value = float(
        db.query(func.coalesce(func.sum(Invoice.amount), 0))
        .join(Submission)
        .filter(Submission.status.in_([status.value for status in DECIDABLE_STATUSES]), _LIVE)
        .scalar()
        or 0
    )
    return DashboardData(
        status_counts=status_counts,
        total=sum(status_counts.values()),
        unique_farmers=unique,
        repeat_farmers=repeat,
        top_pin_codes=pins,
        credited_invoice_value=value,
        product_mix=mix,
        points_by_reward_status={s.value: points_by_status.get(s.value, 0) for s in RewardStatus},
        duplicates=duplicates,
        low_confidence=low_confidence,
        fraud_flagged=flagged,
        avg_confidence=float(avg_confidence) if avg_confidence is not None else None,
        queue_invoice_value=queue_invoice_value,
        leaderboard=_leaderboard(db),
        queue=queue,
        submissions=submissions,
        outbound=outbound,
        products=list_products(db),
        trashed_claims=trashed_claims,
        trashed_influencers=trashed_influencers,
    )


def load_case(db: Session, submission_id: str) -> tuple[Submission, list[AuditEvent]] | None:
    submission = (
        db.query(Submission)
        .options(
            joinedload(Submission.invoice).joinedload(Invoice.lines),
            joinedload(Submission.reward),
            joinedload(Submission.influencer),
            joinedload(Submission.audit_events),
        )
        .filter(Submission.id == submission_id, _LIVE)
        .first()
    )
    if submission is None:
        return None
    events = sorted(submission.audit_events, key=lambda event: event.created_at)
    return submission, events
