"""Injected clock dependency so time-sensitive queries never rely on DB now()."""

from datetime import UTC, datetime
from typing import Protocol


class Clock(Protocol):
    """Protocol providing the current UTC timestamp."""

    def now(self) -> datetime:
        """Return the current timezone-aware UTC datetime."""
        ...


class SystemClock:
    """Production clock backed by UTC system time."""

    def now(self) -> datetime:
        """Return the current UTC datetime."""
        return datetime.now(UTC)


def get_clock() -> Clock:
    """FastAPI dependency returning the active Clock implementation."""
    return SystemClock()
