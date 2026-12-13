"""Schemas for court availability queries."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class AvailabilitySlotResponse(BaseModel):
    """Single hourly slot with availability and hourly price."""

    starts_at: datetime
    ends_at: datetime
    available: bool
    price_cents: int
    is_peak: bool


class CourtAvailabilityResponse(BaseModel):
    """Availability response for a single court across a requested range."""

    court_id: UUID
    venue_id: UUID
    timezone: str
    slots: list[AvailabilitySlotResponse]
