"""Schemas for booking cancellation endpoints."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel

from app.models.reservation import ReservationStatus


class CancelScope(StrEnum):
    """Scope of a cancellation request."""

    OCCURRENCE = "occurrence"
    SERIES = "series"


class CancelledOccurrenceResponse(BaseModel):
    """Cancellation result for one reservation occurrence."""

    id: UUID
    status: ReservationStatus
    cancelled_at: datetime
    refund_cents: int


class CancelBookingResponse(BaseModel):
    """Response returned after cancelling one occurrence or a future series."""

    group_id: UUID
    scope: CancelScope
    total_refund_cents: int
    cancelled: list[CancelledOccurrenceResponse]
