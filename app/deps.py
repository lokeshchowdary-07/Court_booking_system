"""Header-based caller identification dependencies (not real security)."""

import hmac
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header

from app.config import Settings, get_settings
from app.errors import ForbiddenError, ValidationAppError


def get_member_id(
    x_member_id: Annotated[str | None, Header(alias="X-Member-Id")] = None,
) -> UUID:
    """Extract and validate the member UUID from the X-Member-Id header."""
    if x_member_id is None or not x_member_id.strip():
        raise ForbiddenError("Missing X-Member-Id header.")
    try:
        return UUID(x_member_id.strip())
    except ValueError as exc:
        raise ValidationAppError("X-Member-Id must be a valid UUID.") from exc


def require_staff(
    settings: Annotated[Settings, Depends(get_settings)],
    x_staff_key: Annotated[str | None, Header(alias="X-Staff-Key")] = None,
) -> None:
    """Verify the X-Staff-Key header matches the configured staff secret."""
    if x_staff_key is None or not hmac.compare_digest(x_staff_key, settings.staff_key):
        raise ForbiddenError("Invalid or missing X-Staff-Key header.")
