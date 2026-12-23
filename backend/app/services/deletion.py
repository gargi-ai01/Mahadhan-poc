"""
Module: app.services.deletion
Purpose: The recycle bin for claims. Deleting takes credited points back, restoring
credits them again, and a permanent delete removes the claim and its bill file.
"""
from __future__ import annotations

import logging
from datetime import timedelta

from sqlalchemy import delete, func, update
from sqlalchemy.orm import Session

from app.clients.mahadhan import MahadhanClient
from app.core.clock import utcnow
from app.core.config import Settings
from app.core.errors import ConflictError, NotFoundError, UpstreamError
from app.models import (
    AuditEvent,
    Invoice,
    InvoiceLine,
    Reward,
    RewardStatus,
    Submission,
    SubmissionStatus,
)
from app.models.submission import CLAIMED_STATUSES
from app.services import storage
from app.services.audit import write_audit
from app.services.claims import load_submission
from app.services.rewards import credit_submission
from app.services.validation import find_duplicate

logger = logging.getLogger(__name__)

# A claim in these states is being read or credited right now, unless it is old
# enough that the request must have died part-way.
_IN_PROGRESS = (SubmissionStatus.SUBMITTED, SubmissionStatus.APPROVED)
_IN_PROGRESS_WINDOW = timedelta(minutes=10)

_CHANGED = "This claim just changed. Reload the page and try again."


def _move(db: Session, submission: Submission, *, to_bin: bool, **values: object) -> None:
    """Conditional UPDATE: of two simultaneous clicks only one gets past this."""
    current = Submission.deleted_at.is_(None) if to_bin else Submission.deleted_at.isnot(None)
    result = db.execute(
        update(Submission)
        .where(Submission.id == submission.id, Submission.status == submission.status, current)
        .values(deleted_at=utcnow() if to_bin else None, **values)
    )
    db.commit()
    if result.rowcount != 1:
        raise ConflictError(_CHANGED)


def _in_bin(db: Session, submission_id: str) -> Submission:
    submission = db.get(Submission, submission_id)
    if submission is None or submission.deleted_at is None:
        raise NotFoundError("This claim is not in the recycle bin. Reload the page.")
    return submission


def trash_claim(db: Session, submission_id: str, *, client: MahadhanClient, actor: str) -> None:
    submission = db.get(Submission, submission_id)
    if submission is None or submission.deleted_at is not None:
        raise NotFoundError("This claim was already deleted. Reload the page.")
    if (
        submission.status in _IN_PROGRESS
        and submission.updated_at > utcnow() - _IN_PROGRESS_WINDOW
    ):
        raise ConflictError("This claim is still being processed. Try again in a few minutes.")

    _move(db, submission, to_bin=True)
    reward = submission.reward
    reversed_points = 0
    if reward and reward.status == RewardStatus.CREDITED:
        try:
            client.reverse_points(
                mobile=submission.mobile, points=reward.points,
                transaction_id=reward.transaction_id or "",
            )
        except UpstreamError as error:
            logger.error("Reversal failed for submission %s", submission_id, exc_info=True)
            submission.deleted_at = None
            db.commit()
            write_audit(
                db, submission_id=submission_id, action="REVERSAL_FAILED",
                detail=(error.detail or error.message)[:300], actor=actor,
            )
            raise UpstreamError(
                "The points could not be taken back, so the claim was not deleted. "
                "Try again later."
            ) from error
        reversed_points = reward.points
        reward.status = RewardStatus.REVERSED
        db.commit()
    write_audit(
        db, submission_id=submission_id, action="CLAIM_DELETED",
        detail=f"status={submission.status}; points_reversed={reversed_points}", actor=actor,
    )


def _settle_same_bill(db: Session, submission: Submission, *, recredit: bool) -> None:
    """The bill may have been claimed again while this claim was in the bin."""
    invoice = submission.invoice
    number = (invoice.invoice_number or "").strip() if invoice else ""
    if not number or submission.status not in CLAIMED_STATUSES:
        return
    other = find_duplicate(db, number, submission.id)
    if other is None:
        return
    if recredit and other.submission.status != SubmissionStatus.MANUAL_REVIEW:
        raise ConflictError(
            f"Invoice {number} has since been claimed by {other.submission.farmer_name}. "
            "Delete that claim first if this one should be restored."
        )
    # Whichever claim still needs an admin decision carries the duplicate flag.
    if recredit:
        other.duplicate_of_id = invoice.id
    else:
        invoice.duplicate_of_id = other.id


def restore_claim(
    db: Session, submission_id: str, *, client: MahadhanClient, settings: Settings, actor: str
) -> Submission:
    submission = _in_bin(db, submission_id)
    recredit = bool(submission.reward and submission.reward.status == RewardStatus.REVERSED)
    _settle_same_bill(db, submission, recredit=recredit)
    if not recredit:
        _move(db, submission, to_bin=False)
        write_audit(db, submission_id=submission_id, action="CLAIM_RESTORED", actor=actor)
        return submission

    _move(db, submission, to_bin=False, status=SubmissionStatus.APPROVED, updated_at=utcnow())
    write_audit(db, submission_id=submission_id, action="CLAIM_RESTORED", actor=actor)
    return credit_submission(
        db, load_submission(db, submission_id), client=client, settings=settings, actor=actor
    )


def _remove_file(file_path: str, settings: Settings) -> None:
    try:
        path, _ = storage.resolve_upload(storage.stored_name_of(file_path), settings=settings)
        path.unlink()
    except NotFoundError:
        return  # already gone
    except OSError:
        logger.warning("Could not remove the bill file of a deleted claim", exc_info=True)


def purge_claim(db: Session, submission_id: str, *, settings: Settings, actor: str) -> None:
    """Permanent. The audit events stay, unlinked, so there is a record of the removal."""
    submission = _in_bin(db, submission_id)
    invoice, reward = submission.invoice, submission.reward
    file_path = invoice.file_path if invoice else None
    summary = (
        f"claim={submission_id}; status={submission.status}; "
        f"invoice={(invoice.invoice_number if invoice else None) or 'none'}; "
        f"points={submission.points_calculated or 0}; "
        f"reward={reward.status if reward else 'none'}; "
        f"txn={(reward.transaction_id if reward else None) or 'none'}"
    )

    # One transaction: either everything below happens or nothing does.
    db.execute(
        update(AuditEvent)
        .where(AuditEvent.submission_id == submission_id)
        .values(
            submission_id=None,
            detail=f"claim={submission_id}; " + func.coalesce(AuditEvent.detail, ""),
        )
        .execution_options(synchronize_session=False)
    )
    if invoice:
        db.execute(delete(InvoiceLine).where(InvoiceLine.invoice_id == invoice.id))
    db.execute(delete(Invoice).where(Invoice.submission_id == submission_id))
    db.execute(delete(Reward).where(Reward.submission_id == submission_id))
    removed = db.execute(
        delete(Submission).where(
            Submission.id == submission_id, Submission.deleted_at.isnot(None)
        )
    )
    if removed.rowcount != 1:  # restored or purged meanwhile
        db.rollback()
        raise ConflictError(_CHANGED)
    db.add(AuditEvent(action="CLAIM_PURGED", detail=summary, actor=actor))
    db.commit()
    if file_path:
        _remove_file(file_path, settings)
