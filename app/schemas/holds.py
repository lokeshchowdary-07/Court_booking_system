"""Schemas for hold creation and confirmation endpoints."""

from datetime import datetime
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.models.reservation import ReservationStatus


class HoldCreateRequest(BaseModel):
    """Request payload for creating a single or weekly recurring hold."""

    court_id: UUID
    starts_at: AwareDatetime
    duration_hours: int = Field(gt=0)
    recurrence_weeks: int = Field(default=1, ge=1)


class ReservationItemResponse(BaseModel):
    """Serialized view of one reservation occurrence."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    group_id: UUID
    court_id: UUID
    member_id: UUID
    starts_at: datetime
    ends_at: datetime
    status: ReservationStatus
    expires_at: datetime | None
    price_cents: int


class HoldResponse(BaseModel):
    """Response returned after creating or idempotently re-posting a hold."""

    hold_id: UUID
    status: ReservationStatus
    expires_at: datetime | None
    total_price_cents: int
    occurrences: list[ReservationItemResponse]


class ConfirmResponse(BaseModel):
    """Response returned after confirming a hold."""

    booking_id: UUID
    status: ReservationStatus
    confirmed_at: datetime
    total_price_cents: int
    occurrences: list[ReservationItemResponse]
