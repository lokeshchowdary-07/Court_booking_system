"""Per-venue hourly pricing rule ORM model."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, SmallInteger
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class PriceRule(Base):
    """Peak and off-peak hourly pricing window in venue local time."""

    __tablename__ = "price_rules"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    venue_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("venues.id"),
        nullable=False,
        index=True,
    )
    weekday: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    start_hour_local: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    end_hour_local: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    is_peak: Mapped[bool] = mapped_column(Boolean, nullable=False)
    hourly_rate_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
