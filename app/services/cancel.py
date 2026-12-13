"""Booking cancellation service signature (implementation intentionally deferred)."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.clock import Clock
from app.schemas.bookings import CancelBookingResponse, CancelScope


def cancel_booking(
    session: Session,
    clock: Clock,
    member_id: UUID,
    reservation_id: UUID,
    scope: CancelScope,
) -> CancelBookingResponse:
    """Idempotently cancel one reservation occurrence or all future occurrences in a series.

    Evaluates the 24-hour refund cutoff independently per occurrence against the
    injected clock and records refund ledger entries in the same transaction.
    """
    raise NotImplementedError
