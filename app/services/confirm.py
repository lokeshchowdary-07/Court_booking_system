"""Hold confirmation service signature (implementation intentionally deferred)."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.clock import Clock
from app.schemas.holds import ConfirmResponse


def confirm_hold(
    session: Session,
    clock: Clock,
    member_id: UUID,
    hold_id: UUID,
) -> ConfirmResponse:
    """Idempotently confirm a live hold group into confirmed bookings.

    Locks the reservation rows in starts_at order, transitions held rows with
    expires_at > now to confirmed, and records charge ledger entries in the same
    transaction. Returns existing confirmation on retry; raises HoldExpiredError
    if expired or InvalidStateError if cancelled.
    """
    raise NotImplementedError
