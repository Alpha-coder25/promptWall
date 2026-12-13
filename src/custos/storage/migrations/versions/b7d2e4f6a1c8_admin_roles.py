"""admin roles

Extends ``admin_users`` with project scoping, password storage and account status, maps
the legacy ``viewer``/``admin`` roles, and disables every pre-existing row. Downgrade is
lossy by design: ``org_admin`` becomes ``admin`` and every other role becomes ``viewer``.

Revision ID: b7d2e4f6a1c8
Revises: 843ca46d44e8
Create Date: 2026-12-08 10:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7d2e4f6a1c8"
down_revision: str | None = "843ca46d44e8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Step 1: add the columns. The old role check has to go before the role mapping,
    # because 'org_admin' is not a valid legacy value.
    with op.batch_alter_table("admin_users", naming_convention={}) as batch:
        batch.add_column(sa.Column("project_id", sa.Uuid(), nullable=True))
        batch.add_column(sa.Column("password_hash", sa.String(length=255), nullable=True))
        batch.add_column(
            sa.Column("status", sa.String(length=20), nullable=False, server_default="invited")
        )
        batch.drop_constraint("role_valid", type_="check")

    # Steps 2 and 3: map roles and disable every existing row. Rows are kept, and
    # project_id stays null because none of them has a known project.
    op.execute("UPDATE admin_users SET role = 'org_admin' WHERE role = 'admin'")
    op.execute("UPDATE admin_users SET role = 'viewer' WHERE role NOT IN ('viewer', 'org_admin')")
    op.execute("UPDATE admin_users SET status = 'disabled'")

    # Step 4-6: new checks, the project foreign key and both indexes.
    with op.batch_alter_table("admin_users", naming_convention={}) as batch:
        batch.create_check_constraint(
            "role_valid",
            "role IN ('viewer', 'analyst', 'approver', 'policy_admin', 'org_admin')",
        )
        batch.create_check_constraint(
            "status_valid", "status IN ('invited', 'active', 'disabled')"
        )
        batch.create_check_constraint(
            "requires_project", "status = 'disabled' OR project_id IS NOT NULL"
        )
        batch.create_check_constraint(
            "active_requires_password",
            "status <> 'active' OR password_hash IS NOT NULL",
        )
        batch.create_foreign_key(
            "fk_admin_users_project_id_projects",
            "projects",
            ["project_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        batch.alter_column("status", server_default=None)
        batch.create_index("ix_admin_users_project_role", ["project_id", "role"])
        batch.create_index("ix_admin_users_project_status", ["project_id", "status"])


def downgrade() -> None:
    # Lossy: the narrower role set has no equivalent for the new roles.
    with op.batch_alter_table("admin_users", naming_convention={}) as batch:
        batch.drop_index("ix_admin_users_project_status")
        batch.drop_index("ix_admin_users_project_role")
        batch.drop_constraint("active_requires_password", type_="check")
        batch.drop_constraint("requires_project", type_="check")
        batch.drop_constraint("status_valid", type_="check")
        batch.drop_constraint("role_valid", type_="check")

    op.execute("UPDATE admin_users SET role = 'admin' WHERE role = 'org_admin'")
    op.execute("UPDATE admin_users SET role = 'viewer' WHERE role NOT IN ('viewer', 'admin')")

    with op.batch_alter_table("admin_users", naming_convention={}) as batch:
        batch.create_check_constraint(
            "role_valid", "role IN ('viewer', 'admin')"
        )
        batch.drop_column("status")
        batch.drop_column("password_hash")
        batch.drop_column("project_id")
