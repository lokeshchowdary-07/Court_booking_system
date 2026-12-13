"""Schemas for staff court utilization reports."""

from datetime import date
from uuid import UUID

from pydantic import BaseModel


class CourtUtilizationItem(BaseModel):
    """Weekly utilization metrics for a single court."""

    court_id: UUID
    court_name: str
    venue_id: UUID
    week_start: date
    week_end: date
    confirmed_hours: int
    operating_hours: int
    utilization_rate: float


class StaffUtilizationResponse(BaseModel):
    """Staff utilization summary across courts for a Monday-Sunday week."""

    week_start: date
    week_end: date
    courts: list[CourtUtilizationItem]
