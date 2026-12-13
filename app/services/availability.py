"""Court availability service signature (implementation intentionally deferred)."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.clock import Clock
from app.schemas.courts import CourtAvailabilityResponse


def get_court_availability(
    session: Session,
    clock: Clock,
    court_id: UUID,
    from_at: datetime | date,
    to_at: datetime | date,
) -> CourtAvailabilityResponse:
    """Return hourly slots with availability and pricing for a court and range.

    Read-only query that ignores expired holds (expires_at <= clock.now())
    without mutating reservation rows.
    """
    raise NotImplementedError
