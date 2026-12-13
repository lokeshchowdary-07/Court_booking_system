"""Hold creation service signature (implementation intentionally deferred)."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.clock import Clock
from app.schemas.holds import HoldCreateRequest, HoldResponse


def create_hold(
    session: Session,
    clock: Clock,
    member_id: UUID,
    request: HoldCreateRequest,
) -> HoldResponse:
    """Create a single or weekly recurring hold within one database transaction.

    Enforces active-booking cap under a member row lock, lazily expires stale
    overlapping holds, snapshots hourly pricing, and relies on the Postgres
    exclusion constraint to prevent double-booking under concurrency.
    """
    raise NotImplementedError
