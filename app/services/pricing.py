"""Hourly pricing service signatures (implementation intentionally deferred)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session


def get_hourly_rate_cents(
    session: Session,
    venue_id: UUID,
    slot_start_utc: datetime,
) -> tuple[int, bool]:
    """Look up the hourly rate in cents and whether the hour is peak in venue local time."""
    raise NotImplementedError


def calculate_booking_price_cents(
    session: Session,
    venue_id: UUID,
    starts_at_utc: datetime,
    duration_hours: int,
) -> int:
    """Sum hourly rates across all hours covered by a single booking occurrence."""
    raise NotImplementedError
