"""Domain errors mapped to stable HTTP status codes and error codes."""

from enum import StrEnum

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ErrorCode(StrEnum):
    """Machine-readable error codes defined by the system design."""

    SLOT_TAKEN = "SLOT_TAKEN"
    CAP_EXCEEDED = "CAP_EXCEEDED"
    HOLD_EXPIRED = "HOLD_EXPIRED"
    NOT_FOUND = "NOT_FOUND"
    INVALID_STATE = "INVALID_STATE"
    VALIDATION = "VALIDATION"
    FORBIDDEN = "FORBIDDEN"


class AppError(Exception):
    """Base application error carrying HTTP status and machine error code."""

    status_code: int
    code: ErrorCode
    message: str
    details: dict[str, object] | None

    def __init__(
        self,
        status_code: int,
        code: ErrorCode,
        message: str,
        details: dict[str, object] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


class SlotTakenError(AppError):
    """Raised when a requested slot overlaps an active hold or booking."""

    def __init__(
        self,
        message: str = "Requested slot is already taken.",
        conflicting_dates: list[str] | None = None,
    ) -> None:
        details: dict[str, object] | None = None
        if conflicting_dates is not None:
            details = {"conflicting_dates": conflicting_dates}
        super().__init__(status.HTTP_409_CONFLICT, ErrorCode.SLOT_TAKEN, message, details)


class CapExceededError(AppError):
    """Raised when a member reaches the active future booking limit."""

    def __init__(self, message: str = "Active booking cap exceeded.") -> None:
        super().__init__(status.HTTP_409_CONFLICT, ErrorCode.CAP_EXCEEDED, message)


class HoldExpiredError(AppError):
    """Raised when attempting to confirm an expired hold."""

    def __init__(self, message: str = "Hold has expired.") -> None:
        super().__init__(status.HTTP_410_GONE, ErrorCode.HOLD_EXPIRED, message)


class NotFoundError(AppError):
    """Raised when a requested resource cannot be found."""

    def __init__(self, message: str = "Resource not found.") -> None:
        super().__init__(status.HTTP_404_NOT_FOUND, ErrorCode.NOT_FOUND, message)


class InvalidStateError(AppError):
    """Raised when a state transition is invalid for the reservation's status."""

    def __init__(self, message: str = "Invalid reservation state for operation.") -> None:
        super().__init__(status.HTTP_409_CONFLICT, ErrorCode.INVALID_STATE, message)


class ValidationAppError(AppError):
    """Raised when domain validation fails."""

    def __init__(
        self,
        message: str = "Validation error.",
        details: dict[str, object] | None = None,
    ) -> None:
        super().__init__(
            422,
            ErrorCode.VALIDATION,
            message,
            details,
        )


class ForbiddenError(AppError):
    """Raised when caller credentials or ownership checks fail."""

    def __init__(self, message: str = "Forbidden.") -> None:
        super().__init__(status.HTTP_403_FORBIDDEN, ErrorCode.FORBIDDEN, message)


async def _app_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, AppError):
        raise exc
    error_body: dict[str, object] = {
        "code": exc.code.value,
        "message": exc.message,
    }
    if exc.details is not None:
        error_body["details"] = exc.details
    return JSONResponse(status_code=exc.status_code, content={"error": error_body})


async def _validation_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise exc
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": ErrorCode.VALIDATION.value,
                "message": "Request validation failed.",
                "details": {"errors": exc.errors()},
            }
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register domain and request validation exception handlers on the FastAPI app."""
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_error_handler)
