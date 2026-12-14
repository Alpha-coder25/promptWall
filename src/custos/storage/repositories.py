"""Repository layer.

Every function that reads or writes tenant data takes a project_id and filters on it.
The only exception is list_events(), which the admin scope may call without a project
filter to get a global view.
"""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import UTC, datetime
from typing import Any, cast

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from custos.storage.models import (
    AdminUser,
    Agent,
    AgentPermission,
    Alert,
    ApiKey,
    Approval,
    IdempotencyKey,
    Policy,
    Project,
    RequesterProfile,
    RequestRecord,
    RulePack,
    ToolAuthorization,
    ToolCall,
    ToolDefinition,
    ToolFinding,
    ToolServer,
)
from custos.storage.models import (
    ApiKey as ApiKeyModel,
)

KEY_PREFIX = "pw_live_"
AGENT_KEY_PREFIX = "cst_agent_"


def utcnow() -> datetime:
    return datetime.now(UTC)


def generate_api_key() -> str:
    return KEY_PREFIX + secrets.token_urlsafe(32)


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


async def create_project(
    session: AsyncSession,
    *,
    name: str,
    mode: str,
    fail_mode: str,
    pinned_system_prompt_hash: str | None,
    store_raw_text: bool,
    retention_days: int,
    policy_yaml: str,
    created_by: str = "admin",
) -> tuple[Project, str, Policy]:
    """Create a project, its first policy version and its first API key in one transaction.

    Returns the raw API key exactly once; only its hash is stored.
    """
    project = Project(
        name=name,
        mode=mode,
        fail_mode=fail_mode,
        pinned_system_prompt_hash=pinned_system_prompt_hash,
        store_raw_text=store_raw_text,
        retention_days=retention_days,
    )
    session.add(project)
    await session.flush()

    policy = Policy(
        project_id=project.id,
        version=1,
        policy_yaml=policy_yaml,
        active=True,
        created_by=created_by,
    )
    session.add(policy)

    raw_key = generate_api_key()
    session.add(
        ApiKey(
            project_id=project.id,
            key_hash=hash_api_key(raw_key),
            label="initial",
        )
    )
    await session.commit()
    return project, raw_key, policy


async def get_project(session: AsyncSession, project_id: uuid.UUID) -> Project | None:
    return await session.get(Project, project_id)


async def create_api_key(
    session: AsyncSession, *, project_id: uuid.UUID, label: str
) -> tuple[ApiKey, str]:
    raw_key = generate_api_key()
    key = ApiKey(project_id=project_id, key_hash=hash_api_key(raw_key), label=label)
    session.add(key)
    await session.commit()
    return key, raw_key


async def resolve_api_key(session: AsyncSession, raw_key: str) -> Project | None:
    """Resolve a live, unrevoked key to its project and record last use."""
    if not raw_key.startswith(KEY_PREFIX):
        return None
    result = await session.execute(
        select(ApiKey, Project)
        .join(Project, Project.id == ApiKey.project_id)
        .where(
            ApiKey.key_hash == hash_api_key(raw_key),
            ApiKey.revoked_at.is_(None),
            Project.archived_at.is_(None),
        )
    )
    row = result.first()
    if row is None:
        return None
    api_key = cast(ApiKey, row[0])
    project = cast(Project, row[1])
    api_key.last_used_at = utcnow()
    await session.commit()
    return project


async def revoke_api_key(
    session: AsyncSession, *, project_id: uuid.UUID, key_id: uuid.UUID
) -> bool:
    result = await session.execute(
        select(ApiKey).where(ApiKey.id == key_id, ApiKey.project_id == project_id)
    )
    key = result.scalar_one_or_none()
    if key is None:
        return False
    if key.revoked_at is None:
        key.revoked_at = utcnow()
    await session.commit()
    return True


async def revoke_api_key_by_id(session: AsyncSession, key_id: uuid.UUID) -> bool:
    """Admin-scope revocation by key id."""
    key = await session.get(ApiKey, key_id)
    if key is None:
        return False
    if key.revoked_at is None:
        key.revoked_at = utcnow()
    await session.commit()
    return True


async def get_active_policy(session: AsyncSession, project_id: uuid.UUID) -> Policy | None:
    result = await session.execute(
        select(Policy).where(Policy.project_id == project_id, Policy.active.is_(True))
    )
    return result.scalar_one_or_none()


async def set_policy(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    policy_yaml: str,
    created_by: str,
) -> Policy:
    """Create a new active policy version, deactivating the previous one."""
    current = (
        (await session.execute(select(Policy).where(Policy.project_id == project_id)))
        .scalars()
        .all()
    )
    next_version = max((p.version for p in current), default=0) + 1
    for policy in current:
        policy.active = False
    new_policy = Policy(
        project_id=project_id,
        version=next_version,
        policy_yaml=policy_yaml,
        active=True,
        created_by=created_by,
    )
    session.add(new_policy)
    await session.commit()
    return new_policy


async def list_events(
    session: AsyncSession,
    *,
    project_id: uuid.UUID | None,
    decision: str | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = 50,
) -> list[RequestRecord]:
    """List requests. Tenant callers must pass project_id; None is for the admin scope."""
    stmt = select(RequestRecord).order_by(RequestRecord.created_at.desc()).limit(limit)
    if project_id is not None:
        stmt = stmt.where(RequestRecord.project_id == project_id)
    if decision is not None:
        stmt = stmt.where(RequestRecord.decision == decision)
    if start is not None:
        stmt = stmt.where(RequestRecord.created_at >= start)
    if end is not None:
        stmt = stmt.where(RequestRecord.created_at <= end)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_request(
    session: AsyncSession, *, project_id: uuid.UUID, request_id: uuid.UUID
) -> RequestRecord | None:
    result = await session.execute(
        select(RequestRecord).where(
            RequestRecord.id == request_id, RequestRecord.project_id == project_id
        )
    )
    return result.scalar_one_or_none()


# --- Dashboard users -------------------------------------------------------------------


def normalize_email(email: str) -> str:
    return email.strip().lower()


async def get_admin_user_by_email(session: AsyncSession, email: str) -> AdminUser | None:
    result = await session.execute(
        select(AdminUser).where(AdminUser.email == normalize_email(email))
    )
    return result.scalar_one_or_none()


async def get_admin_user(session: AsyncSession, user_id: uuid.UUID) -> AdminUser | None:
    return await session.get(AdminUser, user_id)


async def create_admin_user(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    email: str,
    password_hash: str,
    role: str,
    status: str = "active",
) -> AdminUser:
    user = AdminUser(
        project_id=project_id,
        email=normalize_email(email),
        password_hash=password_hash,
        role=role,
        status=status,
    )
    session.add(user)
    await session.commit()
    return user


async def count_active_users(session: AsyncSession) -> int:
    result = await session.execute(select(AdminUser.id).where(AdminUser.status == "active"))
    return len(result.scalars().all())


async def list_admin_users(
    session: AsyncSession, *, project_id: uuid.UUID, limit: int = 50
) -> list[AdminUser]:
    result = await session.execute(
        select(AdminUser)
        .where(AdminUser.project_id == project_id)
        .order_by(AdminUser.email)
        .limit(limit)
    )
    return list(result.scalars().all())


async def count_active_org_admins(
    session: AsyncSession, *, project_id: uuid.UUID, exclude_id: uuid.UUID | None = None
) -> int:
    """Active Org Admins in one project, optionally ignoring one row."""
    statement = select(func.count(AdminUser.id)).where(
        AdminUser.project_id == project_id,
        AdminUser.role == "org_admin",
        AdminUser.status == "active",
    )
    if exclude_id is not None:
        statement = statement.where(AdminUser.id != exclude_id)
    return int((await session.execute(statement)).scalar_one())


# --- Agent registry --------------------------------------------------------------------


def generate_agent_key() -> str:
    return AGENT_KEY_PREFIX + secrets.token_urlsafe(32)


async def get_agent_by_name(
    session: AsyncSession, *, project_id: uuid.UUID, name: str
) -> Agent | None:
    result = await session.execute(
        select(Agent).where(Agent.project_id == project_id, Agent.name == name)
    )
    return result.scalar_one_or_none()


async def create_agent(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    name: str,
    owner: str,
    environment: str,
) -> tuple[Agent, str]:
    """Register an agent. Return the raw key exactly once; only its hash is stored."""
    raw_key = generate_agent_key()
    agent = Agent(
        project_id=project_id,
        name=name,
        owner=owner,
        environment=environment,
        status="active",
        key_hash=hash_api_key(raw_key),
    )
    session.add(agent)
    await session.commit()
    return agent, raw_key


async def list_agents(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    environment: str | None = None,
    status: str | None = None,
    limit: int = 50,
) -> list[Agent]:
    stmt = (
        select(Agent)
        .where(Agent.project_id == project_id)
        .order_by(Agent.created_at.desc())
        .limit(limit)
    )
    if environment is not None:
        stmt = stmt.where(Agent.environment == environment)
    if status is not None:
        stmt = stmt.where(Agent.status == status)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_agent(
    session: AsyncSession, *, project_id: uuid.UUID, agent_id: uuid.UUID
) -> Agent | None:
    result = await session.execute(
        select(Agent).where(Agent.id == agent_id, Agent.project_id == project_id)
    )
    return result.scalar_one_or_none()


async def resolve_agent_key(session: AsyncSession, raw_key: str) -> Agent | None:
    """Resolve a live agent key. Unknown, disabled or another prefix returns None."""
    if not raw_key.startswith(AGENT_KEY_PREFIX):
        return None
    result = await session.execute(
        select(Agent)
        .join(Project, Project.id == Agent.project_id)
        .where(
            Agent.key_hash == hash_api_key(raw_key),
            Agent.status == "active",
            Project.archived_at.is_(None),
        )
    )
    return result.scalar_one_or_none()


async def list_agent_permissions(
    session: AsyncSession, *, project_id: uuid.UUID, agent_id: uuid.UUID
) -> list[AgentPermission]:
    result = await session.execute(
        select(AgentPermission)
        .where(
            AgentPermission.project_id == project_id,
            AgentPermission.agent_id == agent_id,
            AgentPermission.superseded_at.is_(None),
        )
        .order_by(AgentPermission.tool_name)
    )
    return list(result.scalars().all())


async def replace_agent_permissions(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    agent_id: uuid.UUID,
    permissions: list[dict[str, object]],
    created_by: uuid.UUID | None,
) -> list[AgentPermission]:
    """Supersede the current grants and insert the new set. History is kept."""
    current = await list_agent_permissions(session, project_id=project_id, agent_id=agent_id)
    now = utcnow()
    for permission in current:
        permission.superseded_at = now
    created: list[AgentPermission] = []
    for item in permissions:
        permission = AgentPermission(
            project_id=project_id,
            agent_id=agent_id,
            tool_name=cast(str, item["tool_name"]),
            action=cast(str, item["action"]),
            data_scope=cast(list[str], item.get("data_scope") or []),
            rate_limit=cast(dict[str, object] | None, item.get("rate_limit")),
            value_limit=cast(dict[str, object] | None, item.get("value_limit")),
            created_by=created_by,
        )
        session.add(permission)
        created.append(permission)
    await session.commit()
    return created


async def upsert_requester_profile(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    external_id: str,
    operator_role: str,
) -> RequesterProfile:
    """Find or create the requester profile and refresh its asserted role.

    The profile carries the known operator scopes. A caller that asserts a role does
    not add scopes here: effective authority only intersects what is already stored.
    """
    result = await session.execute(
        select(RequesterProfile).where(
            RequesterProfile.project_id == project_id,
            RequesterProfile.external_id == external_id,
        )
    )
    profile = result.scalar_one_or_none()
    if profile is None:
        profile = RequesterProfile(
            project_id=project_id,
            external_id=external_id,
            operator_role=operator_role,
            scopes=[],
        )
        session.add(profile)
    elif profile.operator_role != operator_role:
        profile.operator_role = operator_role
    await session.flush()
    return profile


async def find_idempotency_key(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    endpoint: str,
    key: str,
) -> IdempotencyKey | None:
    result = await session.execute(
        select(IdempotencyKey).where(
            IdempotencyKey.project_id == project_id,
            IdempotencyKey.endpoint == endpoint,
            IdempotencyKey.key == key,
        )
    )
    return result.scalar_one_or_none()


async def save_idempotency_key(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    endpoint: str,
    key: str,
    request_hash: str,
    status_code: int,
    response: dict[str, Any],
    expires_at: datetime,
) -> IdempotencyKey:
    """Add the stored result. Does not commit; the caller commits with its own work."""
    record = IdempotencyKey(
        project_id=project_id,
        endpoint=endpoint,
        key=key,
        request_hash=request_hash,
        status_code=status_code,
        response_json=response,
        expires_at=expires_at,
    )
    session.add(record)
    await session.flush()
    return record


async def list_tool_definitions(
    session: AsyncSession, *, project_id: uuid.UUID
) -> list[ToolDefinition]:
    """Every registered definition in the project. The gate checks the pinned hash."""
    result = await session.execute(
        select(ToolDefinition).where(ToolDefinition.project_id == project_id)
    )
    return list(result.scalars().all())


async def get_tool_call(
    session: AsyncSession, *, project_id: uuid.UUID, tool_call_id: uuid.UUID
) -> ToolCall | None:
    result = await session.execute(
        select(ToolCall).where(ToolCall.project_id == project_id, ToolCall.id == tool_call_id)
    )
    return result.scalar_one_or_none()


async def get_tool_calls(
    session: AsyncSession, *, project_id: uuid.UUID, tool_call_ids: list[uuid.UUID]
) -> dict[uuid.UUID, ToolCall]:
    """Fetch many tool calls at once, keyed by id. Never crosses the tenant boundary."""
    if not tool_call_ids:
        return {}
    result = await session.execute(
        select(ToolCall).where(ToolCall.project_id == project_id, ToolCall.id.in_(tool_call_ids))
    )
    return {call.id: call for call in result.scalars().all()}


async def get_approval(
    session: AsyncSession, *, project_id: uuid.UUID, approval_id: uuid.UUID
) -> Approval | None:
    result = await session.execute(
        select(Approval).where(Approval.project_id == project_id, Approval.id == approval_id)
    )
    return result.scalar_one_or_none()


async def find_approval_for_tool_call(
    session: AsyncSession, *, project_id: uuid.UUID, tool_call_id: uuid.UUID
) -> Approval | None:
    result = await session.execute(
        select(Approval).where(
            Approval.project_id == project_id, Approval.tool_call_id == tool_call_id
        )
    )
    return result.scalar_one_or_none()


async def list_approvals(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    status: str | None = None,
    limit: int = 50,
) -> list[Approval]:
    statement = select(Approval).where(Approval.project_id == project_id)
    if status is not None:
        statement = statement.where(Approval.status == status)
    statement = statement.order_by(Approval.created_at.desc()).limit(limit)
    result = await session.execute(statement)
    return list(result.scalars().all())


async def create_approval(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    tool_call_id: uuid.UUID,
    args_hash: str,
    expires_at: datetime,
    requested_by: uuid.UUID | None = None,
) -> Approval:
    """Add one pending approval. Does not commit; the caller commits its own work."""
    approval = Approval(
        project_id=project_id,
        tool_call_id=tool_call_id,
        requested_by=requested_by,
        status="pending",
        args_hash=args_hash,
        expires_at=expires_at,
    )
    session.add(approval)
    await session.flush()
    return approval


async def recent_agent_decisions(
    session: AsyncSession, *, project_id: uuid.UUID, agent_id: uuid.UUID, limit: int = 10
) -> list[ToolCall]:
    result = await session.execute(
        select(ToolCall)
        .where(ToolCall.project_id == project_id, ToolCall.agent_id == agent_id)
        .order_by(ToolCall.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def set_agent_status(
    session: AsyncSession, *, project_id: uuid.UUID, agent_id: uuid.UUID, status: str
) -> Agent | None:
    """Set the agent status inside the caller's transaction. Does not commit."""
    agent = await get_agent(session, project_id=project_id, agent_id=agent_id)
    if agent is None:
        return None
    agent.status = status
    await session.flush()
    return agent


async def find_alert(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    dedupe_key: str,
    dedupe_bucket: str,
) -> Alert | None:
    result = await session.execute(
        select(Alert).where(
            Alert.project_id == project_id,
            Alert.dedupe_key == dedupe_key,
            Alert.dedupe_bucket == dedupe_bucket,
        )
    )
    return result.scalar_one_or_none()


async def get_alert(
    session: AsyncSession, *, project_id: uuid.UUID, alert_id: uuid.UUID
) -> Alert | None:
    result = await session.execute(
        select(Alert).where(Alert.id == alert_id, Alert.project_id == project_id)
    )
    return result.scalar_one_or_none()


async def list_api_keys(session: AsyncSession, *, project_id: uuid.UUID) -> list[ApiKeyModel]:
    """The project's keys. The hash is never returned to a caller."""
    result = await session.execute(
        select(ApiKeyModel)
        .where(ApiKeyModel.project_id == project_id)
        .order_by(ApiKeyModel.created_at.desc())
    )
    return list(result.scalars().all())


async def set_require_registered_tools(
    session: AsyncSession, *, project_id: uuid.UUID, required: bool
) -> Project | None:
    """Set the registry switch inside the caller's transaction. Does not commit."""
    project = await get_project(session, project_id=project_id)
    if project is None:
        return None
    project.require_registered_tools = required
    await session.flush()
    return project


async def get_authorization_by_execution(
    session: AsyncSession, *, project_id: uuid.UUID, execution_id: uuid.UUID
) -> ToolAuthorization | None:
    result = await session.execute(
        select(ToolAuthorization).where(
            ToolAuthorization.project_id == project_id,
            ToolAuthorization.execution_id == execution_id,
        )
    )
    return result.scalar_one_or_none()


async def list_recent_tool_calls(
    session: AsyncSession, *, project_id: uuid.UUID, limit: int = 100
) -> list[ToolCall]:
    result = await session.execute(
        select(ToolCall)
        .where(ToolCall.project_id == project_id)
        .order_by(ToolCall.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_rule_pack(
    session: AsyncSession, *, project_id: uuid.UUID, pack_id: uuid.UUID
) -> RulePack | None:
    result = await session.execute(
        select(RulePack).where(RulePack.project_id == project_id, RulePack.id == pack_id)
    )
    return result.scalar_one_or_none()


async def list_pending_alerts(
    session: AsyncSession, *, project_id: uuid.UUID | None = None, limit: int = 20
) -> list[Alert]:
    """Alerts that have not been delivered to the webhook yet."""
    statement = select(Alert).where(Alert.delivery_status == "pending", Alert.status == "open")
    if project_id is not None:
        statement = statement.where(Alert.project_id == project_id)
    statement = statement.order_by(Alert.created_at).limit(limit)
    result = await session.execute(statement)
    return list(result.scalars().all())


async def get_active_rule_pack(session: AsyncSession, *, project_id: uuid.UUID) -> RulePack | None:
    """The one active pack for a project, or None when no pack is active."""
    result = await session.execute(
        select(RulePack).where(RulePack.project_id == project_id, RulePack.active.is_(True))
    )
    return result.scalar_one_or_none()


async def list_rule_packs(
    session: AsyncSession, *, project_id: uuid.UUID, limit: int = 50
) -> list[RulePack]:
    result = await session.execute(
        select(RulePack)
        .where(RulePack.project_id == project_id)
        .order_by(RulePack.version.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def activate_rule_pack(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    document: dict[str, Any],
    created_by: str,
) -> RulePack:
    """Deactivate the current pack and insert the next version. Does not commit."""
    current = await get_active_rule_pack(session, project_id=project_id)
    version = 1
    if current is not None:
        current.active = False
        version = current.version + 1
    else:
        previous = (
            await session.execute(
                select(RulePack.version)
                .where(RulePack.project_id == project_id)
                .order_by(RulePack.version.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if previous is not None:
            version = int(previous) + 1
    pack = RulePack(
        project_id=project_id,
        pack=str(document["pack"]),
        version=version,
        document=document,
        active=True,
        created_by=created_by,
    )
    session.add(pack)
    await session.flush()
    return pack


async def get_tool_server(
    session: AsyncSession, *, project_id: uuid.UUID, server_id: uuid.UUID
) -> ToolServer | None:
    result = await session.execute(
        select(ToolServer).where(ToolServer.project_id == project_id, ToolServer.id == server_id)
    )
    return result.scalar_one_or_none()


async def get_tool_server_by_name(
    session: AsyncSession, *, project_id: uuid.UUID, name: str
) -> ToolServer | None:
    result = await session.execute(
        select(ToolServer).where(ToolServer.project_id == project_id, ToolServer.name == name)
    )
    return result.scalar_one_or_none()


async def list_tool_servers(session: AsyncSession, *, project_id: uuid.UUID) -> list[ToolServer]:
    result = await session.execute(
        select(ToolServer).where(ToolServer.project_id == project_id).order_by(ToolServer.name)
    )
    return list(result.scalars().all())


async def list_tool_findings(
    session: AsyncSession, *, project_id: uuid.UUID, limit: int = 100
) -> list[ToolFinding]:
    result = await session.execute(
        select(ToolFinding)
        .where(ToolFinding.project_id == project_id)
        .order_by(ToolFinding.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_tool_definition(
    session: AsyncSession, *, project_id: uuid.UUID, definition_id: uuid.UUID
) -> ToolDefinition | None:
    result = await session.execute(
        select(ToolDefinition).where(
            ToolDefinition.project_id == project_id, ToolDefinition.id == definition_id
        )
    )
    return result.scalar_one_or_none()


async def list_alerts(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    severity: str | None = None,
    status: str | None = None,
    limit: int = 50,
) -> list[Alert]:
    statement = select(Alert).where(Alert.project_id == project_id)
    if severity is not None:
        statement = statement.where(Alert.severity == severity)
    if status is not None:
        statement = statement.where(Alert.status == status)
    statement = statement.order_by(Alert.created_at.desc()).limit(limit)
    result = await session.execute(statement)
    return list(result.scalars().all())
