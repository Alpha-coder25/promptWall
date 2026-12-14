"""Admin API: projects, keys, policies, users and events.

Every route uses `require_role(...)` with an explicit set from `core.rbac`. The older
shared `ADMIN_TOKEN` no longer authenticates here. Mutations also need the CSRF header
from the session cookie.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse

from custos.api.auth import UserContext, require_role
from custos.api.helpers import error_response
from custos.api.routes_auth import user_out
from custos.api.schemas import ApiKeyCreate, PolicyUpdate, ProjectCreate, UserUpdateRequest
from custos.core.policy import load_default_policy_text, parse_policy_yaml
from custos.core.rbac import (
    ORG_ADMIN_ROLES,
    POLICY_ADMIN_ROLES,
    VIEW_ROLES,
    is_valid_role,
)
from custos.storage.repositories import (
    count_active_org_admins,
    create_api_key,
    create_project,
    get_admin_user,
    get_project,
    list_admin_users,
    list_api_keys,
    list_events,
    revoke_api_key_by_id,
    set_policy,
)

router = APIRouter(prefix="/admin", tags=["admin"])

USER_STATUSES = ("invited", "active", "disabled")


def _project_out(project: Any) -> dict[str, Any]:
    return {
        "id": str(project.id),
        "name": project.name,
        "mode": project.mode,
        "fail_mode": project.fail_mode,
        "pinned_system_prompt_hash": project.pinned_system_prompt_hash,
        "store_raw_text": project.store_raw_text,
        "retention_days": project.retention_days,
    }


@router.post("/projects", status_code=201)
async def create_project_endpoint(
    payload: ProjectCreate,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*ORG_ADMIN_ROLES))],
) -> JSONResponse:
    settings = request.app.state.settings
    if payload.policy_yaml is not None:
        policy_yaml = payload.policy_yaml
    else:
        policy_yaml = load_default_policy_text(settings.default_policy_path)
    try:
        parse_policy_yaml(policy_yaml)
    except ValueError as exc:
        return error_response(400, str(exc), "invalid_policy", "invalid_request_error")

    db = request.app.state.db
    async with db.session() as session:
        project, raw_key, policy = await create_project(
            session,
            name=payload.name,
            mode=payload.mode,
            fail_mode=payload.fail_mode,
            pinned_system_prompt_hash=payload.pinned_system_prompt_hash,
            store_raw_text=payload.store_raw_text,
            retention_days=payload.retention_days,
            policy_yaml=policy_yaml,
        )
        return JSONResponse(
            {
                "project": _project_out(project),
                "api_key": raw_key,
                "policy_version": policy.version,
            },
            status_code=201,
        )


@router.post("/projects/{project_id}/keys", status_code=201)
async def create_key_endpoint(
    project_id: uuid.UUID,
    payload: ApiKeyCreate,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        project = await get_project(session, project_id)
        if project is None:
            return error_response(404, "Project not found.", "not_found", "invalid_request_error")
        key, raw_key = await create_api_key(session, project_id=project.id, label=payload.label)
        return JSONResponse(
            {"id": str(key.id), "api_key": raw_key, "label": key.label}, status_code=201
        )


@router.get("/keys")
async def list_keys_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        keys = await list_api_keys(session, project_id=user.project_id)
        return JSONResponse(
            {
                "keys": [
                    {
                        "id": str(key.id),
                        "label": key.label,
                        "created_at": key.created_at.isoformat(),
                        "last_used_at": (
                            key.last_used_at.isoformat() if key.last_used_at else None
                        ),
                        "revoked": key.revoked_at is not None,
                    }
                    for key in keys
                ],
                "next_cursor": None,
            }
        )


@router.delete("/keys/{key_id}")
async def revoke_key_endpoint(
    key_id: uuid.UUID,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        revoked = await revoke_api_key_by_id(session, key_id)
        if not revoked:
            return error_response(404, "Key not found.", "not_found", "invalid_request_error")
        return JSONResponse({"revoked": True, "id": str(key_id)})


@router.put("/projects/{project_id}/policy")
async def update_policy_endpoint(
    project_id: uuid.UUID,
    payload: PolicyUpdate,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    try:
        parse_policy_yaml(payload.policy_yaml)
    except ValueError as exc:
        return error_response(400, str(exc), "invalid_policy", "invalid_request_error")

    db = request.app.state.db
    async with db.session() as session:
        project = await get_project(session, project_id)
        if project is None:
            return error_response(404, "Project not found.", "not_found", "invalid_request_error")
        policy = await set_policy(
            session,
            project_id=project.id,
            policy_yaml=payload.policy_yaml,
            created_by=user.email,
        )
        return JSONResponse(
            {
                "policy_version": policy.version,
                "active": policy.active,
                "created_at": policy.created_at.isoformat(),
            }
        )


@router.get("/events")
async def list_events_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
    project_id: Annotated[uuid.UUID | None, Query()] = None,
    decision: Annotated[str | None, Query(pattern="^(allow|sanitize|block)$")] = None,
    start: Annotated[datetime | None, Query()] = None,
    end: Annotated[datetime | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
) -> JSONResponse:
    # A role covers one project. Reading another project's events is refused.
    if project_id is not None and project_id != user.project_id:
        return error_response(
            403,
            "This role may read only its own project.",
            "forbidden_role",
            "permission_error",
        )
    db = request.app.state.db
    async with db.session() as session:
        events = await list_events(
            session,
            project_id=user.project_id,
            decision=decision,
            start=start,
            end=end,
            limit=limit,
        )
        return JSONResponse(
            {
                "count": len(events),
                "events": [
                    {
                        "id": str(event.id),
                        "project_id": str(event.project_id),
                        "decision": event.decision,
                        "inspection_status": event.inspection_status,
                        "final_score": event.final_score,
                        "policy_version": event.policy_version,
                        "latency_ms": event.latency_ms,
                        "content_hash": event.content_hash,
                        "detector_versions": event.detector_versions,
                        "created_at": event.created_at.isoformat(),
                    }
                    for event in events
                ],
            }
        )


@router.get("/users")
async def list_users_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*ORG_ADMIN_ROLES))],
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        rows = await list_admin_users(session, project_id=user.project_id, limit=limit)
        return JSONResponse({"users": [user_out(row) for row in rows], "next_cursor": None})


@router.patch("/users/{user_id}")
async def update_user_endpoint(
    user_id: uuid.UUID,
    payload: UserUpdateRequest,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*ORG_ADMIN_ROLES))],
) -> JSONResponse:
    if payload.role is None and payload.status is None:
        return error_response(
            400,
            "Send a role or a status.",
            "invalid_request",
            "invalid_request_error",
        )
    if payload.role is not None and not is_valid_role(payload.role):
        return error_response(400, "Unknown role.", "invalid_request", "invalid_request_error")
    if payload.status is not None and payload.status not in USER_STATUSES:
        return error_response(400, "Unknown status.", "invalid_request", "invalid_request_error")

    db = request.app.state.db
    async with db.session() as session:
        target = await get_admin_user(session, user_id)
        if target is None or target.project_id != user.project_id:
            return error_response(404, "User not found.", "not_found", "invalid_request_error")

        new_role = payload.role if payload.role is not None else target.role
        new_status = payload.status if payload.status is not None else target.status

        loses_org_admin = target.role == "org_admin" and (
            new_role != "org_admin" or new_status != "active"
        )
        if target.status == "active" and loses_org_admin:
            others = await count_active_org_admins(
                session, project_id=user.project_id, exclude_id=target.id
            )
            if others == 0:
                return error_response(
                    409,
                    "The last Org Admin cannot be demoted or disabled.",
                    "conflict",
                    "invalid_request_error",
                )

        if target.id == user.id and (new_role != target.role or new_status != "active"):
            return error_response(
                403,
                "You cannot change your own role or disable yourself.",
                "forbidden_role",
                "permission_error",
            )

        if new_status == "active" and target.password_hash is None:
            return error_response(
                409,
                "This user has no password. Create the account with the bootstrap CLI.",
                "conflict",
                "invalid_request_error",
            )

        target.role = new_role
        target.status = new_status
        await session.commit()
        return JSONResponse({"user": user_out(target)})
