"""Initial empty placeholder revision.

Revision ID: 0001_placeholder
Revises:
Create Date: 2026-12-13 00:00:00+00:00
"""

from collections.abc import Sequence

revision: str = "0001_placeholder"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Placeholder upgrade with no schema changes yet."""


def downgrade() -> None:
    """Placeholder downgrade with no schema changes yet."""
