"""Admin rules: list rule pack versions and activate a new one.

A pack is validated against `docs/rules-spec.md` before it is stored. A rejected
pack leaves the current version active. Activation needs the Policy Admin role and a
second person; the one-admin demo passes `single_admin_exception`, and that use is
logged by `core.separation`.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from custos.api.auth import UserContext, require_role
from custos.api.helpers import error_response
from custos.api.schemas import RuleActivateRequest, RuleDryRunRequest, RuleRollbackRequest
from custos.core.rbac import POLICY_ADMIN_ROLES, VIEW_ROLES
from custos.core.rules import (
    OUTCOME_DENY,
    OUTCOME_DENY_ALWAYS,
    OUTCOME_REQUIRE_APPROVAL,
    RuleValidationError,
    evaluate,
    load_pack,
)
from custos.core.separation import SeparationOfDutiesBreach, check_rule_activation
from custos.storage.repositories import (
    activate_rule_pack,
    get_agent,
    get_rule_pack,
    list_recent_tool_calls,
    list_rule_packs,
)

router = APIRouter(prefix="/admin/rules", tags=["rules"])


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.isoformat()


def _pack_out(pack: Any, *, include_document: bool = False) -> dict[str, Any]:
    body: dict[str, Any] = {
        "id": str(pack.id),
        "pack": pack.pack,
        "version": pack.version,
        "active": pack.active,
        "created_by": pack.created_by,
        "created_at": _iso(pack.created_at),
        "rule_ids": [str(rule.get("id")) for rule in pack.document.get("rules", [])],
    }
    if include_document:
        body["document"] = pack.document
    return body


@router.get("")
async def list_rules_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        packs = await list_rule_packs(session, project_id=user.project_id)
        return JSONResponse({"packs": [_pack_out(pack) for pack in packs]})


@router.post("/activate")
async def activate_rules_endpoint(
    payload: RuleActivateRequest,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    try:
        document = load_pack(payload.pack_yaml)
    except RuleValidationError as exc:
        where = ".".join(part for part in (exc.rule_id, exc.field) if part)
        suffix = f" at {where}" if where else ""
        return error_response(
            400,
            f"The rule pack is not valid ({exc.code}){suffix}: {exc}",
            "invalid_rule_pack",
            "invalid_request_error",
        )

    try:
        check_rule_activation(
            author_id=user.id,
            activator_id=user.id,
            single_admin_exception=payload.single_admin_exception,
        )
    except SeparationOfDutiesBreach:
        return error_response(
            409,
            "A rule version must be activated by a different user.",
            "self_activation",
            "invalid_request_error",
        )

    db = request.app.state.db
    async with db.session() as session:
        pack = await activate_rule_pack(
            session,
            project_id=user.project_id,
            document=document,
            created_by=user.email,
        )
        await session.commit()
        return JSONResponse({"pack": _pack_out(pack, include_document=True)}, status_code=201)


def _decision(outcome: str) -> str:
    if outcome in {OUTCOME_DENY, OUTCOME_DENY_ALWAYS}:
        return "deny"
    if outcome == OUTCOME_REQUIRE_APPROVAL:
        return "needs_approval"
    return "allow"


@router.post("/dry-run")
async def dry_run_rules_endpoint(
    payload: RuleDryRunRequest,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    """Evaluate a candidate pack against recorded tool calls. It never acts."""
    try:
        document = load_pack(payload.pack_yaml)
    except RuleValidationError as exc:
        where = ".".join(part for part in (exc.rule_id, exc.field) if part)
        suffix = f" at {where}" if where else ""
        return error_response(
            400,
            f"The rule pack is not valid ({exc.code}){suffix}: {exc}",
            "invalid_rule_pack",
            "invalid_request_error",
        )

    db = request.app.state.db
    async with db.session() as session:
        calls = await list_recent_tool_calls(
            session, project_id=user.project_id, limit=payload.limit
        )
        items: list[dict[str, Any]] = []
        changed = 0
        agent_names: dict[uuid.UUID, str] = {}
        for call in calls:
            if call.agent_id not in agent_names:
                agent = await get_agent(session, project_id=user.project_id, agent_id=call.agent_id)
                agent_names[call.agent_id] = agent.name if agent is not None else ""
            result = evaluate(
                {
                    "project_id": str(user.project_id),
                    "rules": document["rules"],
                    "dry_run": True,
                    "tool": call.tool_name,
                    "arguments": call.arguments_json,
                    "agent": agent_names[call.agent_id],
                    "agent_id": str(call.agent_id),
                    "task_scope": list(call.task_scope or []),
                    "context": {},
                }
            )
            after = _decision(result.outcome)
            if after != call.decision:
                changed += 1
                items.append(
                    {
                        "tool_call_id": str(call.id),
                        "tool": call.tool_name,
                        "before": call.decision,
                        "after": after,
                        "matched_rule_ids": list(result.matched_rule_ids),
                    }
                )
        return JSONResponse(
            {
                "evaluated": len(calls),
                "changed": changed,
                "items": items,
                "note": (
                    "Requester role, untrusted context and limit counters are not stored "
                    "with a tool call, so a rule that needs them cannot match here."
                ),
            }
        )


@router.post("/{pack_id}/rollback")
async def rollback_rules_endpoint(
    pack_id: uuid.UUID,
    payload: RuleRollbackRequest,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*POLICY_ADMIN_ROLES))],
) -> JSONResponse:
    """Reactivate an earlier pack as a new version. The old row is not edited."""
    db = request.app.state.db
    async with db.session() as session:
        pack = await get_rule_pack(session, project_id=user.project_id, pack_id=pack_id)
        if pack is None:
            return error_response(404, "Rule pack not found.", "not_found", "invalid_request_error")
        try:
            check_rule_activation(
                author_id=user.id,
                activator_id=user.id,
                single_admin_exception=payload.single_admin_exception,
            )
        except SeparationOfDutiesBreach:
            return error_response(
                409,
                "A rule version must be activated by a different user.",
                "self_activation",
                "invalid_request_error",
            )
        new_pack = await activate_rule_pack(
            session,
            project_id=user.project_id,
            document=pack.document,
            created_by=user.email,
        )
        await session.commit()
        return JSONResponse(
            {
                "pack": _pack_out(new_pack),
                "restored_from": str(pack.id),
                "restored_version": pack.version,
            }
        )


@router.get("/active")
async def active_rule_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        packs = await list_rule_packs(session, project_id=user.project_id)
        active = next((pack for pack in packs if pack.active), None)
        if active is None:
            return JSONResponse({"pack": None})
        return JSONResponse({"pack": _pack_out(active, include_document=True)})


__all__ = ["router"]
