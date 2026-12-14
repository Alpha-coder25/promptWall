"""enforcement and delivery columns

Adds the project registry switch, the stored execution id on an authorization and
the alert delivery fields.

Revision ID: e3a7c1d9f4b6
Revises: d9f1c3a7b2e4
Create Date: 2026-12-14 12:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e3a7c1d9f4b6"
down_revision: str | None = "d9f1c3a7b2e4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "projects",
        sa.Column(
            "require_registered_tools",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )
    op.add_column("tool_authorizations", sa.Column("execution_id", sa.Uuid(), nullable=True))
    op.create_index(
        "ix_tool_authorizations_execution_id",
        "tool_authorizations",
        ["execution_id"],
        unique=False,
    )
    op.add_column(
        "alerts",
        sa.Column(
            "delivery_status",
            sa.String(length=20),
            nullable=False,
            server_default="pending",
        ),
    )
    op.add_column(
        "alerts",
        sa.Column(
            "delivery_attempts",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )
    op.add_column("alerts", sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("alerts", sa.Column("last_error", sa.String(length=300), nullable=True))


def downgrade() -> None:
    op.drop_column("alerts", "last_error")
    op.drop_column("alerts", "delivered_at")
    op.drop_column("alerts", "delivery_attempts")
    op.drop_column("alerts", "delivery_status")
    op.drop_index("ix_tool_authorizations_execution_id", table_name="tool_authorizations")
    op.drop_column("tool_authorizations", "execution_id")
    op.drop_column("projects", "require_registered_tools")
