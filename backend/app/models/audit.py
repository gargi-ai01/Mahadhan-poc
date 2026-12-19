"""Append-only audit trail."""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.clock import utcnow
from app.core.database import Base, new_id

if TYPE_CHECKING:
    from app.models.submission import Submission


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
