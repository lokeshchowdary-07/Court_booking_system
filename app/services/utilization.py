"""Staff utilization service signature (implementation intentionally deferred)."""

from datetime import date

from sqlalchemy.orm import Session

from app.clock import Clock
from app.schemas.staff import StaffUtilizationResponse


def get_weekly_utilization(
    session: Session,
    clock: Clock,
    week_start: date | None = None,
) -> StaffUtilizationResponse:
    """Compute confirmed booked hours divided by operating hours per court per week.

    Uses Monday-Sunday boundaries evaluated in each venue's local IANA timezone.
    """
    raise NotImplementedError
