"""governance schema

Creates the twelve governance tables in foreign-key order and adds the two audit
hash-chain columns to ``requests``. No demo data is seeded here.

Revision ID: c4e8a1b6d2f9
Revises: b7d2e4f6a1c8
Create Date: 2026-12-08 10:05:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c4e8a1b6d2f9"
down_revision: str | None = "b7d2e4f6a1c8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "agents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("owner", sa.String(length=200), nullable=False),
        sa.Column("environment", sa.String(length=30), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("key_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('active', 'quarantined', 'disabled')",
            name="ck_agents_status_valid",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_agents_project_id_projects",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_agents"),
        sa.UniqueConstraint("key_hash", name="uq_agents_key_hash"),
        sa.UniqueConstraint("project_id", "name", name="uq_agents_project_name"),
    )
    op.create_index("ix_agents_project_id", "agents", ["project_id"], unique=False)
    op.create_index(
        "ix_agents_project_status", "agents", ["project_id", "status"], unique=False
    )

    op.create_table(
        "agent_permissions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("agent_id", sa.Uuid(), nullable=False),
        sa.Column("tool_name", sa.String(length=200), nullable=False),
        sa.Column("action", sa.String(length=20), nullable=False),
        sa.Column("data_scope", sa.JSON(), nullable=False),
        sa.Column("rate_limit", sa.JSON(), nullable=True),
        sa.Column("value_limit", sa.JSON(), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "action IN ('read', 'write', 'execute')",
            name="ck_agent_permissions_action_valid",
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"],
            ["agents.id"],
            name="fk_agent_permissions_agent_id_agents",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["admin_users.id"],
            name="fk_agent_permissions_created_by_admin_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_agent_permissions_project_id_projects",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_agent_permissions"),
    )
    op.create_index(
        "ix_agent_permissions_project_id", "agent_permissions", ["project_id"], unique=False
    )
    op.create_index(
        "ix_agent_permissions_agent_superseded",
        "agent_permissions",
        ["agent_id", "superseded_at"],
        unique=False,
    )
    op.create_index(
        "uq_agent_permissions_active",
        "agent_permissions",
        ["agent_id", "tool_name", "action"],
        unique=True,
        postgresql_where=sa.text("superseded_at IS NULL"),
        sqlite_where=sa.text("superseded_at IS NULL"),
    )

    op.create_table(
        "requester_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("external_id", sa.String(length=200), nullable=False),
        sa.Column("operator_role", sa.String(length=60), nullable=False),
        sa.Column("scopes", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_requester_profiles_project_id_projects",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_requester_profiles"),
        sa.UniqueConstraint(
            "project_id", "external_id", name="uq_requester_profiles_project_external"
        ),
    )
    op.create_index(
        "ix_requester_profiles_project_id",
        "requester_profiles",
        ["project_id"],
        unique=False,
    )

    op.create_table(
        "tool_calls",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("agent_id", sa.Uuid(), nullable=False),
        sa.Column("requester_id", sa.Uuid(), nullable=True),
        sa.Column("task_id", sa.String(length=200), nullable=False),
        sa.Column("task_scope", sa.JSON(), nullable=False),
        sa.Column("tool_name", sa.String(length=200), nullable=False),
        sa.Column("arguments_hash", sa.String(length=64), nullable=False),
        sa.Column("arguments_json", sa.JSON(), nullable=False),
        sa.Column("decision", sa.String(length=20), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("matched_rule_ids", sa.JSON(), nullable=False),
        sa.Column("prev_hash", sa.String(length=64), nullable=True),
        sa.Column("row_hash", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "decision IN ('allow', 'deny', 'needs_approval', 'error')",
            name="ck_tool_calls_decision_valid",
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"],
            ["agents.id"],
            name="fk_tool_calls_agent_id_agents",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_tool_calls_project_id_projects",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["requester_id"],
            ["requester_profiles.id"],
            name="fk_tool_calls_requester_id_requester_profiles",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_tool_calls"),
    )
    op.create_index(
        "ix_tool_calls_project_created", "tool_calls", ["project_id", "created_at"], unique=False
    )
    op.create_index(
        "ix_tool_calls_agent_created", "tool_calls", ["agent_id", "created_at"], unique=False
    )
    op.create_index("ix_tool_calls_requester", "tool_calls", ["requester_id"], unique=False)

    op.create_table(
        "approvals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("tool_call_id", sa.Uuid(), nullable=False),
        sa.Column("requested_by", sa.Uuid(), nullable=True),
        sa.Column("decider_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("args_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("prev_hash", sa.String(length=64), nullable=True),
        sa.Column("row_hash", sa.String(length=64), nullable=True),
        sa.CheckConstraint(
            "requested_by IS NULL OR decider_id IS NULL OR requested_by <> decider_id",
            name="ck_approvals_decider_differs",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'refused', 'expired')",
            name="ck_approvals_status_valid",
        ),
        sa.ForeignKeyConstraint(
            ["decider_id"],
            ["admin_users.id"],
            name="fk_approvals_decider_id_admin_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_approvals_project_id_projects",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by"],
            ["admin_users.id"],
            name="fk_approvals_requested_by_admin_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["tool_call_id"],
            ["tool_calls.id"],
            name="fk_approvals_tool_call_id_tool_calls",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_approvals"),
        sa.UniqueConstraint("tool_call_id", name="uq_approvals_tool_call_id"),
    )
    op.create_index(
        "ix_approvals_project_status", "approvals", ["project_id", "status"], unique=False
    )
    op.create_index("ix_approvals_decider", "approvals", ["decider_id"], unique=False)

    op.create_table(
        "tool_authorizations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("tool_call_id", sa.Uuid(), nullable=False),
        sa.Column("agent_id", sa.Uuid(), nullable=False),
        sa.Column("arguments_hash", sa.String(length=64), nullable=False),
        sa.Column("nonce", sa.String(length=64), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("approval_id", sa.Uuid(), nullable=True),
        sa.Column("key_id", sa.String(length=40), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.CheckConstraint(
            "kind <> 'exception' OR approval_id IS NOT NULL",
            name="ck_tool_authorizations_exception_approval",
        ),
        sa.CheckConstraint(
            "kind IN ('normal', 'exception')",
            name="ck_tool_authorizations_kind_valid",
        ),
        sa.CheckConstraint(
            "status IN ('issued', 'consumed', 'expired', 'revoked')",
            name="ck_tool_authorizations_status_valid",
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"],
            ["agents.id"],
            name="fk_tool_authorizations_agent_id_agents",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["approval_id"],
            ["approvals.id"],
            name="fk_tool_authorizations_approval_id_approvals",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_tool_authorizations_project_id_projects",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["tool_call_id"],
            ["tool_calls.id"],
            name="fk_tool_authorizations_tool_call_id_tool_calls",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_tool_authorizations"),
        sa.UniqueConstraint("nonce", name="uq_tool_authorizations_nonce"),
    )
    op.create_index(
        "uq_tool_authorizations_normal_call",
        "tool_authorizations",
        ["tool_call_id"],
        unique=True,
        postgresql_where=sa.text("kind = 'normal'"),
        sqlite_where=sa.text("kind = 'normal'"),
    )
    op.create_index(
        "ix_tool_authorizations_agent_status",
        "tool_authorizations",
        ["agent_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_tool_authorizations_project_status",
        "tool_authorizations",
        ["project_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_tool_authorizations_expires", "tool_authorizations", ["expires_at"], unique=False
    )

    op.create_table(
        "tool_servers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=False),
        sa.Column("approval_state", sa.String(length=20), nullable=False),
        sa.Column("credential_ref", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "approval_state IN ('pending', 'approved', 'blocked')",
            name="ck_tool_servers_approval_state_valid",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_tool_servers_project_id_projects",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_tool_servers"),
        sa.UniqueConstraint("project_id", "name", name="uq_tool_servers_project_name"),
    )
    op.create_index("ix_tool_servers_project_id", "tool_servers", ["project_id"], unique=False)
    op.create_index(
        "ix_tool_servers_project_status",
        "tool_servers",
        ["project_id", "approval_state"],
        unique=False,
    )

    op.create_table(
        "tool_definitions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("server_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("definition_json", sa.JSON(), nullable=False),
        sa.Column("pinned_hash", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("approved_by", sa.Uuid(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'changed', 'blocked')",
            name="ck_tool_definitions_status_valid",
        ),
        sa.ForeignKeyConstraint(
            ["approved_by"],
            ["admin_users.id"],
            name="fk_tool_definitions_approved_by_admin_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_tool_definitions_project_id_projects",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["server_id"],
            ["tool_servers.id"],
            name="fk_tool_definitions_server_id_tool_servers",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_tool_definitions"),
        sa.UniqueConstraint(
            "server_id", "name", "pinned_hash", name="uq_tool_definitions_server_name_hash"
        ),
    )
    op.create_index(
        "ix_tool_definitions_project_status",
        "tool_definitions",
        ["project_id", "status"],
        unique=False,
    )
    op.create_index(
        "ix_tool_definitions_server_name",
        "tool_definitions",
        ["server_id", "name"],
        unique=False,
    )

    op.create_table(
        "tool_findings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("definition_id", sa.Uuid(), nullable=False),
        sa.Column("type", sa.String(length=40), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_tool_findings_severity_valid",
        ),
        sa.CheckConstraint(
            "type IN ('poisoned_definition', 'cross_tool_reference', 'sensitive_path', "
            "'hide_from_user')",
            name="ck_tool_findings_type_valid",
        ),
        sa.ForeignKeyConstraint(
            ["definition_id"],
            ["tool_definitions.id"],
            name="fk_tool_findings_definition_id_tool_definitions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_tool_findings_project_id_projects",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_tool_findings"),
    )
    op.create_index(
        "ix_tool_findings_project_created",
        "tool_findings",
        ["project_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_tool_findings_definition", "tool_findings", ["definition_id"], unique=False
    )

    op.create_table(
        "alerts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("type", sa.String(length=60), nullable=False),
        sa.Column("ref_type", sa.String(length=40), nullable=True),
        sa.Column("ref_id", sa.Uuid(), nullable=True),
        sa.Column("dedupe_key", sa.String(length=200), nullable=False),
        sa.Column("dedupe_bucket", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("acknowledged_by", sa.Uuid(), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_alerts_severity_valid",
        ),
        sa.CheckConstraint(
            "status IN ('open', 'acknowledged')", name="ck_alerts_status_valid"
        ),
        sa.ForeignKeyConstraint(
            ["acknowledged_by"],
            ["admin_users.id"],
            name="fk_alerts_acknowledged_by_admin_users",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_alerts_project_id_projects",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_alerts"),
        sa.UniqueConstraint(
            "project_id", "dedupe_key", "dedupe_bucket", name="uq_alerts_project_dedupe_bucket"
        ),
    )
    op.create_index(
        "ix_alerts_project_created", "alerts", ["project_id", "created_at"], unique=False
    )
    op.create_index("ix_alerts_project_status", "alerts", ["project_id", "status"], unique=False)

    op.create_table(
        "exposure_findings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("server_id", sa.Uuid(), nullable=False),
        sa.Column("check", sa.String(length=80), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("scanned_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_exposure_findings_severity_valid",
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_exposure_findings_project_id_projects",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["server_id"],
            ["tool_servers.id"],
            name="fk_exposure_findings_server_id_tool_servers",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_exposure_findings"),
    )
    op.create_index(
        "ix_exposure_findings_server_scanned",
        "exposure_findings",
        ["server_id", "scanned_at"],
        unique=False,
    )
    op.create_index(
        "ix_exposure_findings_project", "exposure_findings", ["project_id"], unique=False
    )

    op.create_table(
        "idempotency_keys",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("endpoint", sa.String(length=80), nullable=False),
        sa.Column("key", sa.String(length=200), nullable=False),
        sa.Column("request_hash", sa.String(length=64), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column("response_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["projects.id"],
            name="fk_idempotency_keys_project_id_projects",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_idempotency_keys"),
        sa.UniqueConstraint(
            "project_id", "endpoint", "key", name="uq_idempotency_keys_project_endpoint_key"
        ),
    )
    op.create_index(
        "ix_idempotency_keys_expires", "idempotency_keys", ["expires_at"], unique=False
    )

    op.add_column("requests", sa.Column("prev_hash", sa.String(length=64), nullable=True))
    op.add_column("requests", sa.Column("row_hash", sa.String(length=64), nullable=True))


def downgrade() -> None:
    op.drop_column("requests", "row_hash")
    op.drop_column("requests", "prev_hash")

    op.drop_index("ix_idempotency_keys_expires", table_name="idempotency_keys")
    op.drop_table("idempotency_keys")

    op.drop_index("ix_exposure_findings_project", table_name="exposure_findings")
    op.drop_index("ix_exposure_findings_server_scanned", table_name="exposure_findings")
    op.drop_table("exposure_findings")

    op.drop_index("ix_alerts_project_status", table_name="alerts")
    op.drop_index("ix_alerts_project_created", table_name="alerts")
    op.drop_table("alerts")

    op.drop_index("ix_tool_findings_definition", table_name="tool_findings")
    op.drop_index("ix_tool_findings_project_created", table_name="tool_findings")
    op.drop_table("tool_findings")

    op.drop_index("ix_tool_definitions_server_name", table_name="tool_definitions")
    op.drop_index("ix_tool_definitions_project_status", table_name="tool_definitions")
    op.drop_table("tool_definitions")

    op.drop_index("ix_tool_servers_project_status", table_name="tool_servers")
    op.drop_index("ix_tool_servers_project_id", table_name="tool_servers")
    op.drop_table("tool_servers")

    op.drop_index("ix_tool_authorizations_expires", table_name="tool_authorizations")
    op.drop_index("ix_tool_authorizations_project_status", table_name="tool_authorizations")
    op.drop_index("ix_tool_authorizations_agent_status", table_name="tool_authorizations")
    op.drop_index("uq_tool_authorizations_normal_call", table_name="tool_authorizations")
    op.drop_table("tool_authorizations")

    op.drop_index("ix_approvals_decider", table_name="approvals")
    op.drop_index("ix_approvals_project_status", table_name="approvals")
    op.drop_table("approvals")

    op.drop_index("ix_tool_calls_requester", table_name="tool_calls")
    op.drop_index("ix_tool_calls_agent_created", table_name="tool_calls")
    op.drop_index("ix_tool_calls_project_created", table_name="tool_calls")
    op.drop_table("tool_calls")

    op.drop_index("ix_requester_profiles_project_id", table_name="requester_profiles")
    op.drop_table("requester_profiles")

    op.drop_index("uq_agent_permissions_active", table_name="agent_permissions")
    op.drop_index("ix_agent_permissions_agent_superseded", table_name="agent_permissions")
    op.drop_index("ix_agent_permissions_project_id", table_name="agent_permissions")
    op.drop_table("agent_permissions")

    op.drop_index("ix_agents_project_status", table_name="agents")
    op.drop_index("ix_agents_project_id", table_name="agents")
    op.drop_table("agents")
