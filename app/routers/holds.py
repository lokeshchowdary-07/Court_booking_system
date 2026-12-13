"""Hold and confirmation endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_session
from app.deps import get_member_id
from app.schemas.holds import ConfirmResponse, HoldCreateRequest, HoldResponse

router = APIRouter(tags=["holds"])


@router.post("/holds", response_model=HoldResponse, status_code=status.HTTP_201_CREATED)
def create_hold_endpoint(
    payload: HoldCreateRequest,
    member_id: Annotated[UUID, Depends(get_member_id)],
    session: Annotated[Session, Depends(get_session)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> HoldResponse:
    """Validate input for hold creation; business logic is not implemented yet."""
    _ = (payload, member_id, session, clock)
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="not implemented")


@router.post("/holds/{id}/confirm", response_model=ConfirmResponse, status_code=status.HTTP_200_OK)
def confirm_hold_endpoint(
    id: UUID,
    member_id: Annotated[UUID, Depends(get_member_id)],
    session: Annotated[Session, Depends(get_session)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> ConfirmResponse:
    """Validate input for hold confirmation; business logic is not implemented yet."""
    _ = (id, member_id, session, clock)
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="not implemented")
