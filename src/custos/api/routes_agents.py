"""Agent registry and permission grants.

Only the caller's project is visible. The list, create and grant routes use the
`require_role(...)` dependency from Day 3; the agent key is returned once at creation.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse

from custos.api.auth import UserContext, require_role
from custos.api.helpers import error_response
from custos.api.schemas import AgentCreate, AgentPermissionsUpdate, AgentStatusRequest
from custos.core.alerts import raise_alert
from custos.core.gate import canonical_json
from custos.core.rbac import APPROVER_ROLES, POLICY_ADMIN_ROLES, VIEW_ROLES
from custos.storage.repositories import (
    create_agent,
    find_idempotency_key,
    get_agent,
    get_agent_by_name,
    list_agent_permissions,
    list_agents,
    recent_agent_decisions,
    replace_agent_permissions,
    save_idempotency_key,
    set_agent_status,
)

STATUS_IDEMPOTENCY_TTL = timedelta(hours=24)

router = APIRouter(prefix="/admin/agents", tags=["agents"])


def _agent_out(agent: Any) -> dict[str, Any]:
    return {
        "id": str(agent.id),
        "project_id": str(agent.project_id),
        "name": agent.name,
        "owner": agent.owner,
        "environment": agent.environment,
        "status": agent.status,
        "created_at": agent.created_at.isoformat(),
    }


def _permission_out(permission: Any) -> dict[str, Any]:
    return {
        "tool": permission.tool_name,
        "action": permission.action,
        "data_scope": permission.data_scope,
        "rate_limit": permission.rate_limit,
        "value_limit": permission.value_limit,
    }


@router.get("")
async def list_agents_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
    environment: Annotated[str | None, Query(max_length=30)] = None,
    status: Annotated[str | None, Query(pattern="^(active|quarantined|disabled)$")] = None,
    cursor: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        agents = await list_agents(
            session,
            project_id=user.project_id,
            environment=environment,
            status=status,
            limit=limit,
        )
        return JSONResponse(
            {
                "agents": [_agent_out(agent) for agent in agents],
                "next_cursor": None,
            }
        )


@router.post("", status_code=201)
async def create_agent_endpoint(
    payload: AgentCreate,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        if await get_agent_by_name(session, project_id=user.project_id, name=payload.name):
            return error_response(
                409,
                "An agent with this name already exists.",
                "conflict",
                "invalid_request_error",
            )
        agent, raw_key = await create_agent(
            session,
            project_id=user.project_id,
            name=payload.name,
            owner=payload.owner,
            environment=payload.environment,
        )
        return JSONResponse(
            {"agent": _agent_out(agent), "api_key": raw_key},
            status_code=201,
        )


@router.get("/{agent_id}")
async def get_agent_endpoint(
    agent_id: uuid.UUID,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        agent = await get_agent(session, project_id=user.project_id, agent_id=agent_id)
        if agent is None:
            return error_response(404, "Agent not found.", "not_found", "invalid_request_error")
        permissions = await list_agent_permissions(
            session, project_id=user.project_id, agent_id=agent.id
        )
        decisions = await recent_agent_decisions(
            session, project_id=user.project_id, agent_id=agent.id
        )
        return JSONResponse(
            {
                "agent": _agent_out(agent),
                "permissions": [_permission_out(item) for item in permissions],
                "recent_decisions": [
                    {
                        "id": str(call.id),
                        "tool_name": call.tool_name,
                        "decision": call.decision,
                        "reason": call.reason,
                        "matched_rule_ids": call.matched_rule_ids,
                        "created_at": call.created_at.isoformat(),
                    }
                    for call in decisions
                ],
            }
        )


@router.put("/{agent_id}/permissions")
async def replace_permissions_endpoint(
    agent_id: uuid.UUID,
    payload: AgentPermissionsUpdate,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        agent = await get_agent(session, project_id=user.project_id, agent_id=agent_id)
        if agent is None:
            return error_response(404, "Agent not found.", "not_found", "invalid_request_error")
        granted = await replace_agent_permissions(
            session,
            project_id=user.project_id,
            agent_id=agent.id,
            permissions=[
                {
                    "tool_name": item.tool,
                    "action": item.action,
                    "data_scope": item.data_scope,
                    "rate_limit": item.rate_limit,
                    "value_limit": item.value_limit,
                }
                for item in payload.permissions
            ],
            created_by=user.id,
        )
        return JSONResponse(
            {
                "agent_id": str(agent.id),
                "permissions": [_permission_out(item) for item in granted],
            }
        )


async def _change_status(
    *,
    agent_id: uuid.UUID,
    payload: AgentStatusRequest,
    request: Request,
    user: UserContext,
    target: str,
    action: str,
) -> JSONResponse:
    """Quarantine or release an agent, once per Idempotency-Key."""
    idempotency_key = (request.headers.get("Idempotency-Key") or "").strip()
    if not idempotency_key:
        return error_response(
            400,
            "The Idempotency-Key header is required.",
            "invalid_request",
            "invalid_request_error",
        )
    if len(idempotency_key) > 200:
        return error_response(
            400,
            "The Idempotency-Key header is too long.",
            "invalid_request",
            "invalid_request_error",
        )

    endpoint = f"/admin/agents/{agent_id}/{action}"
    request_hash = hashlib.sha256(
        canonical_json({"agent_id": str(agent_id), "reason": payload.reason}).encode("utf-8")
    ).hexdigest()
    db = request.app.state.db

    async with db.session() as session:
        record = await find_idempotency_key(
            session, project_id=user.project_id, endpoint=endpoint, key=idempotency_key
        )
        if record is not None:
            expires_at = record.expires_at
            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=UTC)
            if expires_at > datetime.now(UTC):
                if record.request_hash != request_hash:
                    return error_response(
                        409,
                        "This Idempotency-Key was used for a different request.",
                        "conflict",
                        "invalid_request_error",
                    )
                return JSONResponse(record.response_json, headers={"X-Custos-Replay": "true"})
            await session.delete(record)
            await session.commit()

        agent = await get_agent(session, project_id=user.project_id, agent_id=agent_id)
        if agent is None:
            return error_response(404, "Agent not found.", "not_found", "invalid_request_error")
        if agent.status == "disabled":
            return error_response(
                409, "A disabled agent cannot change status.", "conflict", "invalid_request_error"
            )
        if target == "quarantined" and agent.status == "quarantined":
            return error_response(
                409, "The agent is already quarantined.", "conflict", "invalid_request_error"
            )
        if target == "active" and agent.status != "quarantined":
            return error_response(
                409, "The agent is not quarantined.", "conflict", "invalid_request_error"
            )

        await set_agent_status(
            session, project_id=user.project_id, agent_id=agent.id, status=target
        )
        alert_type = "agent_quarantined" if action == "quarantine" else "agent_released"
        await raise_alert(
            session,
            project_id=user.project_id,
            severity="high" if action == "quarantine" else "low",
            alert_type=alert_type,
            ref_type="agent",
            ref_id=agent.id,
            dedupe_key=f"{alert_type}:{agent.id}",
        )
        body = {"status": target}
        await save_idempotency_key(
            session,
            project_id=user.project_id,
            endpoint=endpoint,
            key=idempotency_key,
            request_hash=request_hash,
            status_code=200,
            response=body,
            expires_at=datetime.now(UTC) + STATUS_IDEMPOTENCY_TTL,
        )
        await session.commit()
        return JSONResponse(body)


@router.post("/{agent_id}/quarantine")
async def quarantine_agent_endpoint(
    agent_id: uuid.UUID,
    payload: AgentStatusRequest,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*APPROVER_ROLES))],
) -> JSONResponse:
    return await _change_status(
        agent_id=agent_id,
        payload=payload,
        request=request,
        user=user,
        target="quarantined",
        action="quarantine",
    )


@router.post("/{agent_id}/release")
async def release_agent_endpoint(
    agent_id: uuid.UUID,
    payload: AgentStatusRequest,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*APPROVER_ROLES))],
) -> JSONResponse:
    return await _change_status(
        agent_id=agent_id,
        payload=payload,
        request=request,
        user=user,
        target="active",
        action="release",
    )
