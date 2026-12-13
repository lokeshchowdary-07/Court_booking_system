"""Court availability endpoint."""

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import AwareDatetime
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_session
from app.schemas.courts import CourtAvailabilityResponse

router = APIRouter(tags=["courts"])


@router.get(
    "/courts/{id}/availability",
    response_model=CourtAvailabilityResponse,
    status_code=status.HTTP_200_OK,
)
def get_court_availability_endpoint(
    id: UUID,
    from_at: Annotated[AwareDatetime | date, Query(alias="from")],
    to_at: Annotated[AwareDatetime | date, Query(alias="to")],
    session: Annotated[Session, Depends(get_session)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> CourtAvailabilityResponse:
    """Validate input for court availability; business logic is not implemented yet."""
    _ = (id, from_at, to_at, session, clock)
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="not implemented")
