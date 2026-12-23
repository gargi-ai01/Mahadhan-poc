"""Influencers and the link opens attributed to them."""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.clock import utcnow
from app.core.database import Base, new_id

if TYPE_CHECKING:
    from app.models.submission import Submission


class Influencer(Base):
    __tablename__ = "influencers"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    referral_id: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Set while the influencer is in the recycle bin.
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    submissions: Mapped[list[Submission]] = relationship(back_populates="influencer")
    link_clicks: Mapped[list[LinkClick]] = relationship(back_populates="influencer")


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
