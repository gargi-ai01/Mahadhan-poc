"""
Module: app.services.influencers
Purpose: Manage influencers: unique referral codes (BR13), rename, pause, the
recycle bin, and QR codes. A code is never reused, because it may be in print.
"""
from __future__ import annotations

import io
import re

import segno
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.clock import utcnow
from app.core.errors import ConflictError, NotFoundError
from app.models import Influencer
from app.services.audit import write_audit

QR_PIXELS_PER_MODULE = 16  # about 600 px wide: sharp on an A4 poster


def _next_referral_id(referral_ids: list[str]) -> str:
    """One past the highest INF number ever issued, deleted influencers included."""
    numbers = [int(match[1]) for code in referral_ids if (match := re.fullmatch(r"INF(\d+)", code))]
    return f"INF{max(numbers, default=0) + 1:03d}"


def _clean_unique_name(existing: list[Influencer], name: str, *, own_id: str | None = None) -> str:
    clean = " ".join(name.split())
    match = next(
        (i for i in existing if i.id != own_id and i.name.casefold() == clean.casefold()), None
    )
    if match:
        where = " in the recycle bin" if match.deleted_at else ""
        raise ConflictError(
            f"{match.name} already exists as {match.referral_id}{where}. "
            "For a different person, add a city or surname."
        )
    return clean


def get_influencer(db: Session, influencer_id: str, *, in_bin: bool = False) -> Influencer:
    influencer = db.get(Influencer, influencer_id)
    if influencer is None or (influencer.deleted_at is not None) != in_bin:
        raise NotFoundError("Influencer not found. Reload the page.")
    return influencer


def create_influencer(db: Session, name: str, *, actor: str) -> Influencer:
    existing = db.query(Influencer).all()
    influencer = Influencer(
        name=_clean_unique_name(existing, name),
        referral_id=_next_referral_id([i.referral_id for i in existing]),
    )
    db.add(influencer)
    try:
        db.commit()
    except IntegrityError as error:  # another admin took the same code first
        db.rollback()
        raise ConflictError("Another influencer was just added. Try again.") from error
    _audit(db, influencer, "INFLUENCER_CREATED", actor)
    return influencer


def update_influencer(
    db: Session, influencer_id: str, *, name: str | None, active: bool | None, actor: str
) -> Influencer:
    influencer = get_influencer(db, influencer_id)
    if name is not None:
        old = influencer.name
        influencer.name = _clean_unique_name(db.query(Influencer).all(), name, own_id=influencer.id)
        db.commit()
        _audit(db, influencer, "INFLUENCER_RENAMED", actor, f"; was={old}")
    if active is not None and active != influencer.active:
        influencer.active = active
        db.commit()
        _audit(db, influencer, "INFLUENCER_RESUMED" if active else "INFLUENCER_PAUSED", actor)
    return influencer


def trash_influencer(db: Session, influencer_id: str, *, actor: str) -> None:
    influencer = get_influencer(db, influencer_id)
    influencer.deleted_at = utcnow()
    db.commit()
    _audit(db, influencer, "INFLUENCER_DELETED", actor)


def restore_influencer(db: Session, influencer_id: str, *, actor: str) -> None:
    influencer = get_influencer(db, influencer_id, in_bin=True)
    influencer.deleted_at = None
    db.commit()
    _audit(db, influencer, "INFLUENCER_RESTORED", actor)


def qr_png(link: str) -> bytes:
    buffer = io.BytesIO()
    segno.make_qr(link, error="m").save(buffer, kind="png", scale=QR_PIXELS_PER_MODULE)
    return buffer.getvalue()


def _audit(db: Session, influencer: Influencer, action: str, actor: str, extra: str = "") -> None:
    write_audit(
        db, action=action, actor=actor,
        detail=f"{influencer.referral_id}; name={influencer.name}{extra}",
    )
