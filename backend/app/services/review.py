"""
Module: app.services.review
Purpose: Admin approve/reject decisions. The state change is a single
conditional UPDATE, so two simultaneous decisions cannot both win (no double credit).
"""
from __future__ import annotations

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.clients.mahadhan import MahadhanClient
from app.core.clock import utcnow
from app.core.config import Settings
from app.core.errors import ConflictError, NotFoundError
from app.models import RewardStatus, Submission, SubmissionStatus
from app.models.submission import DECIDABLE_STATUSES
from app.schemas.admin import ReviewResult
from app.services.audit import write_audit
from app.services.claims import load_submission
from app.services.rewards import credit_submission

ADMIN_ACTOR = "admin"


def to_result(submission: Submission) -> ReviewResult:
    return ReviewResult(
        id=submission.id,
        status=submission.status,
        review_note=submission.review_note,
        transaction_id=submission.reward.transaction_id if submission.reward else None,
    )


def _claim_case(db: Session, submission_id: str, *, to_status: SubmissionStatus, note: str) -> None:
    """Move a decidable case to `to_status`, or raise if someone else already did."""
    result = db.execute(
        update(Submission)
        .where(
            Submission.id == submission_id,
            Submission.deleted_at.is_(None),
            Submission.status.in_([status.value for status in DECIDABLE_STATUSES]),
        )
        .values(status=to_status, review_note=note, updated_at=utcnow())
    )
    db.commit()
    if result.rowcount == 1:
        return
    submission = db.get(Submission, submission_id)
    if submission is None or submission.deleted_at is not None:
        raise NotFoundError("Case not found.")
    raise ConflictError("This case has already been decided.")


def reject_case(db: Session, submission_id: str, note: str | None) -> ReviewResult:
    review_note = note or "Rejected by admin."
    _claim_case(db, submission_id, to_status=SubmissionStatus.REJECTED, note=review_note)
    submission = load_submission(db, submission_id)
    submission.rejection_reason = note or "Rejected after manual review."
    submission.reason_code = "ADMIN_REJECTED"
    if submission.reward:
        submission.reward.status = RewardStatus.BLOCKED
    db.commit()
    write_audit(
        db, submission_id=submission_id, action="ADMIN_REJECTED", detail=note, actor=ADMIN_ACTOR
    )
    return to_result(submission)


def approve_case(
    db: Session,
    submission_id: str,
    note: str | None,
    *,
    client: MahadhanClient,
    settings: Settings,
) -> ReviewResult:
    review_note = note or "Approved by admin."
    _claim_case(db, submission_id, to_status=SubmissionStatus.APPROVED, note=review_note)
    write_audit(
        db, submission_id=submission_id, action="ADMIN_APPROVED", detail=note, actor=ADMIN_ACTOR
    )
    submission = credit_submission(
        db, load_submission(db, submission_id), client=client, settings=settings, actor=ADMIN_ACTOR
    )
    return to_result(submission)
