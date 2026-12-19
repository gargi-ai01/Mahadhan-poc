from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.ids import new_id


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Influencer(Base):
    __tablename__ = "influencers"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    referral_id: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    submissions: Mapped[list["Submission"]] = relationship(back_populates="influencer")
    link_clicks: Mapped[list["LinkClick"]] = relationship(back_populates="influencer")


class Farmer(Base):
    __tablename__ = "farmers"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    mobile: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    name: Mapped[str | None] = mapped_column(String, nullable=True)
    pin_code: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    submissions: Mapped[list["Submission"]] = relationship(back_populates="farmer")


class OtpChallenge(Base):
    __tablename__ = "otp_challenges"
    __table_args__ = (Index("ix_otp_challenges_mobile", "mobile"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    mobile: Mapped[str] = mapped_column(String, nullable=False)
    code: Mapped[str] = mapped_column(String, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    sku: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    keywords: Mapped[str] = mapped_column(String, nullable=False)
    points_per_unit: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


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
    status: Mapped[str] = mapped_column(String, default="SUBMITTED", nullable=False)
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
    review_note: Mapped[str | None] = mapped_column(String, nullable=True)
    points_calculated: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    farmer: Mapped[Farmer | None] = relationship(back_populates="submissions")
    influencer: Mapped[Influencer | None] = relationship(back_populates="submissions")
    invoice: Mapped["Invoice | None"] = relationship(
        back_populates="submission", uselist=False
    )
    reward: Mapped["Reward | None"] = relationship(
        back_populates="submission", uselist=False
    )
    audit_events: Mapped[list["AuditEvent"]] = relationship(back_populates="submission")


class Invoice(Base):
    __tablename__ = "invoices"
    __table_args__ = (Index("ix_invoices_invoice_number", "invoice_number"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    submission_id: Mapped[str] = mapped_column(
        String, ForeignKey("submissions.id"), unique=True, nullable=False
    )
    file_path: Mapped[str] = mapped_column(String, nullable=False)
    file_name: Mapped[str] = mapped_column(String, nullable=False)
    mime_type: Mapped[str] = mapped_column(String, nullable=False)
    invoice_number: Mapped[str | None] = mapped_column(String, nullable=True)
    invoice_date: Mapped[str | None] = mapped_column(String, nullable=True)
    dealer_name: Mapped[str | None] = mapped_column(String, nullable=True)
    amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    extracted_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    duplicate_of_id: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    submission: Mapped[Submission] = relationship(back_populates="invoice")
    lines: Mapped[list["InvoiceLine"]] = relationship(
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
    status: Mapped[str] = mapped_column(String, default="PENDING", nullable=False)
    credited_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    submission: Mapped[Submission] = relationship(back_populates="reward")


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (Index("ix_audit_events_submission_id", "submission_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    submission_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("submissions.id"), nullable=True
    )
    action: Mapped[str] = mapped_column(String, nullable=False)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor: Mapped[str] = mapped_column(String, default="system", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    submission: Mapped[Submission | None] = relationship(back_populates="audit_events")


class LinkClick(Base):
    __tablename__ = "link_clicks"
    __table_args__ = (Index("ix_link_clicks_referral_id", "referral_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    referral_id: Mapped[str | None] = mapped_column(String, nullable=True)
    source: Mapped[str | None] = mapped_column(String, nullable=True)
    campaign_id: Mapped[str | None] = mapped_column(String, nullable=True)
    influencer_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("influencers.id"), nullable=True
    )
    user_agent: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    influencer: Mapped[Influencer | None] = relationship(back_populates="link_clicks")


class OutboundMessage(Base):
    __tablename__ = "outbound_messages"
    __table_args__ = (
        Index("ix_outbound_messages_to_mobile", "to_mobile"),
        Index("ix_outbound_messages_status", "status"),
        Index("ix_outbound_messages_submission_id", "submission_id"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    channel: Mapped[str] = mapped_column(String, default="whatsapp", nullable=False)
    to_mobile: Mapped[str] = mapped_column(String, nullable=False)
    template_key: Mapped[str] = mapped_column(String, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String, default="QUEUED", nullable=False)
    submission_id: Mapped[str | None] = mapped_column(String, nullable=True)
    provider_ref: Mapped[str | None] = mapped_column(String, nullable=True)
    error: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
