"""Agent registry and permission grants.

Only the caller's project is visible. The list, create and grant routes use the
`require_role(...)` dependency from Day 3; the agent key is returned once at creation.
"""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse

from custos.api.auth import UserContext, require_role
from custos.api.helpers import error_response
from custos.api.schemas import AgentCreate, AgentPermissionsUpdate
from custos.core.rbac import POLICY_ADMIN_ROLES, VIEW_ROLES
from custos.storage.repositories import (
    create_agent,
    get_agent,
    get_agent_by_name,
    list_agent_permissions,
    list_agents,
    recent_agent_decisions,
    replace_agent_permissions,
)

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
