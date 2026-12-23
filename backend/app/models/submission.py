"""Claim submissions, their invoice, extracted lines, and the reward credit."""
from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.clock import utcnow
from app.core.database import Base, new_id

if TYPE_CHECKING:
    from app.models.audit import AuditEvent
    from app.models.farmer import Farmer
    from app.models.influencer import Influencer


class SubmissionStatus(StrEnum):
    SUBMITTED = "SUBMITTED"
    MANUAL_REVIEW = "MANUAL_REVIEW"
    APPROVED = "APPROVED"  # decided, credit in progress
    CREDITED = "CREDITED"
    CREDIT_FAILED = "CREDIT_FAILED"
    REJECTED = "REJECTED"


# An admin may decide (approve/reject) a case only from these states.
DECIDABLE_STATUSES = (SubmissionStatus.MANUAL_REVIEW, SubmissionStatus.CREDIT_FAILED)
# A second claim of the same invoice number is blocked while one is in these states.
CLAIMED_STATUSES = (
    SubmissionStatus.MANUAL_REVIEW,
    SubmissionStatus.APPROVED,
    SubmissionStatus.CREDITED,
    SubmissionStatus.CREDIT_FAILED,
)


class RewardStatus(StrEnum):
    PENDING = "PENDING"
    CREDITED = "CREDITED"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"
    REVERSED = "REVERSED"  # taken back because the claim was deleted


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (
        Index("ix_submissions_status", "status"),
        Index("ix_submissions_mobile", "mobile"),
        Index("ix_submissions_referral_id", "referral_id"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    channel: Mapped[str] = mapped_column(String, nullable=False)
    campaign_id: Mapped[str | None] = mapped_column(String, nullable=True)
    referral_id: Mapped[str | None] = mapped_column(String, nullable=True)
    typed_referral: Mapped[str | None] = mapped_column(String, nullable=True)
    referral_conflict: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(
        String, default=SubmissionStatus.SUBMITTED, nullable=False
    )
    farmer_name: Mapped[str] = mapped_column(String, nullable=False)
    pin_code: Mapped[str] = mapped_column(String, nullable=False)
    mobile: Mapped[str] = mapped_column(String, nullable=False)
    farmer_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("farmers.id"), nullable=True
    )
    influencer_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("influencers.id"), nullable=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    # Code of the deciding check; farmers see a plain sentence derived from it.
    reason_code: Mapped[str | None] = mapped_column(String, nullable=True)
    review_note: Mapped[str | None] = mapped_column(String, nullable=True)
    points_calculated: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    # Set while the claim is in the recycle bin.
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    farmer: Mapped[Farmer | None] = relationship(back_populates="submissions")
    influencer: Mapped[Influencer | None] = relationship(back_populates="submissions")
    invoice: Mapped[Invoice | None] = relationship(back_populates="submission", uselist=False)
    reward: Mapped[Reward | None] = relationship(back_populates="submission", uselist=False)
    audit_events: Mapped[list[AuditEvent]] = relationship(back_populates="submission")


class Invoice(Base):
    __tablename__ = "invoices"
    __table_args__ = (Index("ix_invoices_invoice_number", "invoice_number"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    submission_id: Mapped[str] = mapped_column(
        String, ForeignKey("submissions.id"), unique=True, nullable=False
    )
    # Stored file name inside the uploads folder. Rows written before the
    # restructure hold a "/api/uploads/<name>" path; only the basename is used.
    file_path: Mapped[str] = mapped_column(String, nullable=False)
    file_name: Mapped[str] = mapped_column(String, nullable=False)
    mime_type: Mapped[str] = mapped_column(String, nullable=False)
    invoice_number: Mapped[str | None] = mapped_column(String, nullable=True)
    invoice_date: Mapped[str | None] = mapped_column(String, nullable=True)
    dealer_name: Mapped[str | None] = mapped_column(String, nullable=True)
    amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    extracted_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    # The admin's corrected reading; extracted_json always keeps the AI's own.
    corrected_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    duplicate_of_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    submission: Mapped[Submission] = relationship(back_populates="invoice")
    lines: Mapped[list[InvoiceLine]] = relationship(
        back_populates="invoice", cascade="all, delete-orphan"
    )


class InvoiceLine(Base):
    __tablename__ = "invoice_lines"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    invoice_id: Mapped[str] = mapped_column(
        String, ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False
    )
    product_name: Mapped[str] = mapped_column(String, nullable=False)
    quantity: Mapped[float | None] = mapped_column(Float, nullable=True)
    amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    matched_sku: Mapped[str | None] = mapped_column(String, nullable=True)
    eligible: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    invoice: Mapped[Invoice] = relationship(back_populates="lines")


class Reward(Base):
    __tablename__ = "rewards"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    submission_id: Mapped[str] = mapped_column(
        String, ForeignKey("submissions.id"), unique=True, nullable=False
    )
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    transaction_id: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, default=RewardStatus.PENDING, nullable=False)
    credited_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    submission: Mapped[Submission] = relationship(back_populates="reward")
