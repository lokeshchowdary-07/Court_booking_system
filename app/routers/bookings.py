"""Booking cancellation endpoint."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_session
from app.deps import get_member_id
from app.schemas.bookings import CancelBookingResponse, CancelScope

router = APIRouter(tags=["bookings"])


@router.post(
    "/bookings/{id}/cancel",
    response_model=CancelBookingResponse,
    status_code=status.HTTP_200_OK,
)
def cancel_booking_endpoint(
    id: UUID,
    member_id: Annotated[UUID, Depends(get_member_id)],
    session: Annotated[Session, Depends(get_session)],
    clock: Annotated[Clock, Depends(get_clock)],
    scope: Annotated[CancelScope, Query()] = CancelScope.OCCURRENCE,
) -> CancelBookingResponse:
    """Validate input for booking cancellation; business logic is not implemented yet."""
    _ = (id, member_id, session, clock, scope)
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="not implemented")
