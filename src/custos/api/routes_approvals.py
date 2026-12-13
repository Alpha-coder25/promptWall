"""Admin approvals: list held calls and decide them.

`GET /admin/approvals` shows the requests of the caller's project. `POST
/admin/approvals/{id}/decide` approves or refuses one. An approval issues a
time-limited single-use exception authorization, bound to the argument hash of the
held call. Only the Approver role decides, so an Org Admin gets 403.

`Idempotency-Key` is required on decide: a repeat returns the first result and its
exception token.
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
from custos.api.schemas import ApprovalDecisionRequest
from custos.core.approvals import (
    ApprovalExpired,
    ApprovalHashMismatch,
    ApprovalNotFound,
    ApprovalNotPending,
    decide_approval,
)
from custos.core.authorizations import authorization_key
from custos.core.gate import canonical_json
from custos.core.rbac import APPROVER_ROLES, VIEW_ROLES
from custos.core.separation import SeparationOfDutiesBreach
from custos.storage.repositories import (
    find_idempotency_key,
    get_tool_calls,
    list_approvals,
    save_idempotency_key,
)

router = APIRouter(prefix="/admin/approvals", tags=["approvals"])

DECIDE_TTL = timedelta(hours=24)


def _decide_endpoint(approval_id: uuid.UUID) -> str:
    return f"/admin/approvals/{approval_id}/decide"


def _decide_request_hash(approval_id: uuid.UUID, payload: ApprovalDecisionRequest) -> str:
    body = canonical_json(
        {
            "approval_id": str(approval_id),
            "decision": payload.decision,
            "args_hash": payload.args_hash,
            "comment": payload.comment,
        }
    )
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def _approval_out(approval: Any, call: Any) -> dict[str, Any]:
    return {
        "id": str(approval.id),
        "project_id": str(approval.project_id),
        "tool_call_id": str(approval.tool_call_id),
        "tool_name": call.tool_name if call is not None else "",
        "arguments": call.arguments_json if call is not None else {},
        "status": approval.status,
        "args_hash": approval.args_hash,
        "requested_by": str(approval.requested_by) if approval.requested_by else None,
        "decider_id": str(approval.decider_id) if approval.decider_id else None,
        "expires_at": approval.expires_at.isoformat(),
        "created_at": approval.created_at.isoformat(),
        "decided_at": approval.decided_at.isoformat() if approval.decided_at else None,
        "comment": approval.comment,
    }


@router.get("")
async def list_approvals_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
    status: Annotated[str | None, Query(pattern="^(pending|approved|refused|expired)$")] = None,
    cursor: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        approvals = await list_approvals(
            session, project_id=user.project_id, status=status, limit=limit
        )
        calls = await get_tool_calls(
            session,
            project_id=user.project_id,
            tool_call_ids=[item.tool_call_id for item in approvals],
        )
        return JSONResponse(
            {
                "approvals": [
                    _approval_out(item, calls.get(item.tool_call_id)) for item in approvals
                ],
                "next_cursor": None,
            }
        )


@router.post("/{approval_id}/decide")
async def decide_approval_endpoint(
    approval_id: uuid.UUID,
    payload: ApprovalDecisionRequest,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*APPROVER_ROLES))],
) -> JSONResponse:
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

    endpoint = _decide_endpoint(approval_id)
    request_hash = _decide_request_hash(approval_id, payload)
    db = request.app.state.db

    async with db.session() as session:
        record = await find_idempotency_key(
            session,
            project_id=user.project_id,
            endpoint=endpoint,
            key=idempotency_key,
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

    secret = authorization_key(request.app.state.settings)
    try:
        async with db.session() as session:
            approval, exception = await decide_approval(
                session,
                project_id=user.project_id,
                approval_id=approval_id,
                decider_id=user.id,
                decision=payload.decision,
                args_hash=payload.args_hash,
                secret=secret,
                comment=payload.comment,
            )
            call = await get_tool_calls(
                session, project_id=user.project_id, tool_call_ids=[approval.tool_call_id]
            )
            body = {
                "approval": _approval_out(approval, call.get(approval.tool_call_id)),
                "exception_authorization": exception,
            }
    except ApprovalNotFound:
        return error_response(404, "Approval not found.", "not_found", "invalid_request_error")
    except ApprovalExpired:
        return error_response(410, "This approval has expired.", "expired", "invalid_request_error")
    except (ApprovalNotPending, ApprovalHashMismatch, SeparationOfDutiesBreach) as exc:
        return error_response(409, str(exc), "conflict", "invalid_request_error")

    async with db.session() as session:
        await save_idempotency_key(
            session,
            project_id=user.project_id,
            endpoint=endpoint,
            key=idempotency_key,
            request_hash=request_hash,
            status_code=200,
            response=body,
            expires_at=datetime.now(UTC) + DECIDE_TTL,
        )
        await session.commit()

    return JSONResponse(body)
