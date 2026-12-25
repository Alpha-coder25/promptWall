"""Admin tool servers: register, discover, scan and approve.

Registration checks the target with `core.netguard` before any fetch. Discovery
fetches the tool list, namespaces each tool as `server.tool`, scans the metadata and
stores a finding for every hit. A definition is `pending` when the scan is clean and
`blocked` when the scan finds a high or critical problem, or when the tool shadows a
tool of another server.

Only an Approver may approve a definition. A blocked definition cannot be approved.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

import httpx
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import delete

from custos.api.auth import UserContext, require_role
from custos.api.helpers import error_response
from custos.api.schemas import ToolPolicyUpdate, ToolServerCreate
from custos.core.alerts import raise_alert
from custos.core.gate import definition_hash
from custos.core.netguard import UnsafeTarget, check_url, fetch_json
from custos.core.rbac import APPROVER_ROLES, POLICY_ADMIN_ROLES, VIEW_ROLES
from custos.core.tool_integrity import canonical_json
from custos.core.tool_scan import scan_definition, shadowing_finding, store_findings
from custos.storage.models import ToolDefinition, ToolFinding, ToolServer
from custos.storage.repositories import (
    get_tool_definition,
    get_tool_server,
    get_tool_server_by_name,
    list_tool_definitions,
    list_tool_findings,
    list_tool_servers,
    set_require_registered_tools,
)

router = APIRouter(prefix="/admin", tags=["tool-servers"])

TOOL_NAME_MAX = 200


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.isoformat()


def _server_out(server: ToolServer) -> dict[str, Any]:
    return {
        "id": str(server.id),
        "name": server.name,
        "url": server.url,
        "approval_state": server.approval_state,
        "credential_ref": server.credential_ref,
        "created_at": _iso(server.created_at),
    }


def _definition_out(definition: ToolDefinition) -> dict[str, Any]:
    return {
        "id": str(definition.id),
        "server_id": str(definition.server_id),
        "name": definition.name,
        "definition": definition.definition_json,
        "pinned_hash": definition.pinned_hash,
        "status": definition.status,
        "approved_by": str(definition.approved_by) if definition.approved_by else None,
        "approved_at": _iso(definition.approved_at),
    }


def _finding_out(finding: Any) -> dict[str, Any]:
    return {
        "id": str(finding.id),
        "definition_id": str(finding.definition_id),
        "type": finding.type,
        "severity": finding.severity,
        "evidence": finding.evidence,
        "created_at": _iso(finding.created_at),
    }


def _parse_tools(payload: Any) -> list[dict[str, Any]]:
    raw = payload.get("tools") if isinstance(payload, dict) else payload
    if not isinstance(raw, list):
        raise ValueError("the tool list must be a list under 'tools'")
    tools: list[dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("every tool must be an object")
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("every tool needs a name")
        if len(name) > TOOL_NAME_MAX:
            raise ValueError(f"tool name is longer than {TOOL_NAME_MAX} characters")
        tools.append(item)
    if not tools:
        raise ValueError("the tool list is empty")
    return tools


@router.get("/tool-servers")
async def list_tool_servers_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        servers = await list_tool_servers(session, project_id=user.project_id)
        definitions = await list_tool_definitions(session, project_id=user.project_id)
    grouped: dict[uuid.UUID, list[dict[str, Any]]] = {}
    for definition in definitions:
        grouped.setdefault(definition.server_id, []).append(_definition_out(definition))
    return JSONResponse(
        {
            "servers": [
                {**_server_out(server), "definitions": grouped.get(server.id, [])}
                for server in servers
            ]
        }
    )


@router.post("/tool-servers")
async def register_tool_server_endpoint(
    payload: ToolServerCreate,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    settings = request.app.state.settings
    try:
        await check_url(
            payload.url, allow_private=settings.allow_private_tool_servers
        )
    except UnsafeTarget as exc:
        return error_response(
            400,
            f"The server URL is refused ({exc.code}): {exc}",
            "unsafe_target",
            "invalid_request_error",
        )

    db = request.app.state.db
    async with db.session() as session:
        existing = await get_tool_server_by_name(
            session, project_id=user.project_id, name=payload.name
        )
        if existing is not None:
            return error_response(
                409,
                "A server with this name already exists.",
                "conflict",
                "invalid_request_error",
            )
        server = ToolServer(
            project_id=user.project_id,
            name=payload.name,
            url=payload.url,
            approval_state="pending",
            credential_ref=payload.credential_ref,
        )
        session.add(server)
        await session.commit()
        return JSONResponse({"server": _server_out(server)}, status_code=201)


@router.post("/tool-servers/{server_id}/discover")
async def discover_tool_server_endpoint(
    server_id: uuid.UUID,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        server = await get_tool_server(session, project_id=user.project_id, server_id=server_id)
        if server is None:
            return error_response(
                404, "Tool server not found.", "not_found", "invalid_request_error"
            )
        settings = request.app.state.settings
        try:
            payload = await fetch_json(
                server.url, allow_private=settings.allow_private_tool_servers
            )
        except UnsafeTarget as exc:
            return error_response(
                400,
                f"The server target is refused ({exc.code}): {exc}",
                "unsafe_target",
                "invalid_request_error",
            )
        except (httpx.HTTPError, ValueError) as exc:
            return error_response(
                502,
                f"The tool server could not be read: {type(exc).__name__}.",
                "tool_server_error",
                "server_error",
            )

        try:
            tools = _parse_tools(payload)
        except ValueError as exc:
            return error_response(422, str(exc), "invalid_tool_list", "invalid_request_error")

        existing = await list_tool_definitions(session, project_id=user.project_id)
        known_names = {item.name for item in existing}
        other_names = {item.name for item in existing if item.server_id != server.id}
        created: list[ToolDefinition] = []
        for tool in tools:
            raw_name = str(tool["name"]).strip()
            name = (
                raw_name if raw_name.startswith(f"{server.name}.") else f"{server.name}.{raw_name}"
            )
            definition = {
                "name": name,
                "description": str(tool.get("description") or ""),
                "inputSchema": tool.get("inputSchema") or tool.get("input_schema"),
            }
            pinned = definition_hash(definition)
            duplicate = next(
                (
                    item
                    for item in existing
                    if item.server_id == server.id
                    and item.name == name
                    and item.pinned_hash == pinned
                ),
                None,
            )
            if duplicate is not None:
                continue

            findings = scan_definition(definition, known_names)
            shadow = shadowing_finding(name, other_names)
            if shadow is not None:
                findings.append(shadow)
            status = (
                "blocked"
                if any(item.severity in {"high", "critical"} for item in findings)
                else "pending"
            )
            row = ToolDefinition(
                project_id=user.project_id,
                server_id=server.id,
                name=name,
                definition_json=definition,
                pinned_hash=pinned,
                status=status,
            )
            session.add(row)
            await session.flush()
            await store_findings(
                session, project_id=user.project_id, definition=row, findings=findings
            )
            if status == "blocked":
                await raise_alert(
                    session,
                    project_id=user.project_id,
                    severity="high",
                    alert_type="tool_definition_blocked",
                    ref_type="tool_definition",
                    ref_id=row.id,
                )
            created.append(row)
            known_names.add(name)

        server.approval_state = "pending"
        await session.commit()
        return JSONResponse(
            {
                "server": _server_out(server),
                "definitions": [_definition_out(item) for item in created],
            }
        )


@router.post("/tool-servers/{server_id}/refresh")
async def refresh_tool_server_endpoint(
    server_id: uuid.UUID,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    """Run discovery again for one server. Same rules and same scan as discover."""
    return await discover_tool_server_endpoint(server_id, request, user)


@router.delete("/tool-servers/{server_id}")
async def delete_tool_server_endpoint(
    server_id: uuid.UUID,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        server = await get_tool_server(session, project_id=user.project_id, server_id=server_id)
        if server is None:
            return error_response(
                404, "Tool server not found.", "not_found", "invalid_request_error"
            )
        definitions = [
            item
            for item in await list_tool_definitions(session, project_id=user.project_id)
            if item.server_id == server.id
        ]
        ids = [item.id for item in definitions]
        if ids:
            await session.execute(
                delete(ToolFinding).where(
                    ToolFinding.project_id == user.project_id,
                    ToolFinding.definition_id.in_(ids),
                )
            )
            await session.execute(
                delete(ToolDefinition).where(
                    ToolDefinition.project_id == user.project_id,
                    ToolDefinition.id.in_(ids),
                )
            )
        await session.delete(server)
        await session.commit()
        return JSONResponse(
            {"deleted": True, "id": str(server_id), "definitions_removed": len(ids)}
        )


@router.put("/projects/{project_id}/tool-policy")
async def update_tool_policy_endpoint(
    project_id: uuid.UUID,
    payload: ToolPolicyUpdate,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    """Require every tool call to match a registered definition."""
    if project_id != user.project_id:
        return error_response(
            403,
            "This role may change only its own project.",
            "forbidden_role",
            "permission_error",
        )
    db = request.app.state.db
    async with db.session() as session:
        project = await set_require_registered_tools(
            session,
            project_id=user.project_id,
            required=payload.require_registered_tools,
        )
        if project is None:
            return error_response(404, "Project not found.", "not_found", "invalid_request_error")
        await session.commit()
        return JSONResponse(
            {
                "project_id": str(project.id),
                "require_registered_tools": project.require_registered_tools,
            }
        )


@router.get("/tool-definitions")
async def list_tool_definitions_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        definitions = await list_tool_definitions(session, project_id=user.project_id)
        return JSONResponse({"definitions": [_definition_out(item) for item in definitions]})


@router.post("/tool-definitions/{definition_id}/approve")
async def approve_tool_definition_endpoint(
    definition_id: uuid.UUID,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*APPROVER_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        definition = await get_tool_definition(
            session, project_id=user.project_id, definition_id=definition_id
        )
        if definition is None:
            return error_response(
                404, "Tool definition not found.", "not_found", "invalid_request_error"
            )
        if definition.status == "blocked":
            return error_response(
                409,
                "A blocked definition cannot be approved.",
                "definition_blocked",
                "invalid_request_error",
            )
        if definition_hash(definition.definition_json) != definition.pinned_hash:
            return error_response(
                409,
                "The definition changed since discovery and must be discovered again.",
                "definition_changed",
                "invalid_request_error",
            )
        findings = [
            item
            for item in await list_tool_findings(session, project_id=user.project_id)
            if item.definition_id == definition.id and item.severity in {"high", "critical"}
        ]
        if findings:
            return error_response(
                409,
                "The definition has an open high finding and cannot be approved.",
                "open_finding",
                "invalid_request_error",
            )
        definition.status = "approved"
        definition.approved_by = user.id
        definition.approved_at = datetime.now(UTC)
        server = await get_tool_server(
            session, project_id=user.project_id, server_id=definition.server_id
        )
        if server is not None:
            siblings = [
                item
                for item in await list_tool_definitions(session, project_id=user.project_id)
                if item.server_id == server.id
            ]
            if siblings and all(item.status == "approved" for item in siblings):
                server.approval_state = "approved"
        await session.commit()
        return JSONResponse({"definition": _definition_out(definition)})


@router.get("/tool-findings")
async def list_tool_findings_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        findings = await list_tool_findings(session, project_id=user.project_id)
        return JSONResponse({"findings": [_finding_out(item) for item in findings]})


__all__ = ["canonical_json", "router"]
