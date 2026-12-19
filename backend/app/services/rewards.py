"""
Module: app.services.rewards
Purpose: Credit an APPROVED submission through the Mahadhan API and record the
result. Shared by auto-approval and admin approval.
"""
from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.clients.mahadhan import MahadhanClient
from app.core.clock import utcnow
from app.core.config import Settings
from app.core.errors import UpstreamError
from app.models import Reward, RewardStatus, Submission, SubmissionStatus
from app.services.audit import write_audit
from app.services.messaging import enqueue_whatsapp_message, reward_credit_message

logger = logging.getLogger(__name__)

CREDIT_FAILED_REASON = "Points could not be credited. An admin can retry the credit."


def _reward_for(db: Session, submission: Submission, points: int) -> Reward:
    reward = submission.reward
    if reward is None:
        reward = Reward(submission_id=submission.id, points=points)
        db.add(reward)
        submission.reward = reward
    reward.points = points
    return reward


def credit_submission(
    db: Session,
    submission: Submission,
    *,
    client: MahadhanClient,
    settings: Settings,
    actor: str,
) -> Submission:
    """Precondition: the submission is APPROVED (callers move it there atomically)."""
    points = submission.points_calculated or 0
    reward = _reward_for(db, submission, points)
    try:
        receipt = client.credit_points(
            mobile=submission.mobile, points=points, submission_id=submission.id
        )
    except UpstreamError as error:
        logger.error("Credit failed for submission %s", submission.id, exc_info=True)
        reward.status = RewardStatus.FAILED
        reward.failure_reason = (error.detail or error.message)[:300]
        submission.status = SubmissionStatus.CREDIT_FAILED
        submission.rejection_reason = CREDIT_FAILED_REASON
        submission.updated_at = utcnow()
        db.commit()
        write_audit(
            db, submission_id=submission.id, action="CREDIT_FAILED",
            detail=reward.failure_reason, actor=actor,
        )
        return submission

    reward.status = RewardStatus.CREDITED
    reward.transaction_id = receipt.transaction_id
    reward.credited_at = utcnow()
    reward.failure_reason = None
    submission.status = SubmissionStatus.CREDITED
    submission.rejection_reason = None
    submission.updated_at = utcnow()
    db.commit()
    write_audit(
        db, submission_id=submission.id, action="CREDITED",
        detail=f"points={points}; txn={receipt.transaction_id}", actor=actor,
    )
    enqueue_whatsapp_message(
        db,
        to_mobile=submission.mobile,
        template_key="reward_credit",
        body=reward_credit_message(points=points, transaction_id=receipt.transaction_id),
        settings=settings,
        submission_id=submission.id,
    )
    return submission
