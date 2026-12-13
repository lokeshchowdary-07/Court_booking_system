"""Staff reporting endpoints."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_session
from app.deps import require_staff
from app.schemas.staff import StaffUtilizationResponse

router = APIRouter(tags=["staff"])


@router.get(
    "/staff/utilization",
    response_model=StaffUtilizationResponse,
    status_code=status.HTTP_200_OK,
)
def get_staff_utilization_endpoint(
    _staff: Annotated[None, Depends(require_staff)],
    session: Annotated[Session, Depends(get_session)],
    clock: Annotated[Clock, Depends(get_clock)],
    week_start: Annotated[date | None, Query()] = None,
) -> StaffUtilizationResponse:
    """Validate input for staff utilization; business logic is not implemented yet."""
    _ = (session, clock, week_start)
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="not implemented")
