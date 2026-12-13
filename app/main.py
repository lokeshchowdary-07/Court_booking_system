"""FastAPI application entrypoint and health endpoint."""

from typing import Annotated

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import get_session
from app.errors import register_exception_handlers
from app.routers import bookings, courts, holds, staff


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    application = FastAPI(title="Court Booking System", version="0.1.0")
    register_exception_handlers(application)

    application.include_router(holds.router)
    application.include_router(bookings.router)
    application.include_router(courts.router)
    application.include_router(staff.router)

    @application.get("/health", tags=["health"])
    def health(session: Annotated[Session, Depends(get_session)]) -> dict[str, str]:
        """Verify database connectivity and service readiness."""
        session.execute(text("SELECT 1"))
        return {"status": "ok"}

    return application


app = create_app()
