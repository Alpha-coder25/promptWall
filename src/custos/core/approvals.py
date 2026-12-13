"""Approval requests for held tool calls, and the exception they grant.

The gate raises an approval request when a rule holds a call. The request is bound to
the argument hash of the call, so an approver approves exactly the action that was
held. A changed call needs a new request.

An approved request issues one exception authorization: signed like a normal one, tied
to the approval, and valid only until the approval expires. The connector burns it at
`POST /v1/tools/consume` like any other authorization.

Backend B calls `create_request(...)` for its rug-pull re-approval flow. The function
commits nothing, so the caller keeps its own transaction.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from custos.core.authorizations import issue_authorization
from custos.storage.models import Approval, ToolAuthorization
from custos.storage.repositories import (
    create_approval,
    find_approval_for_tool_call,
    get_approval,
    get_tool_call,
)

# How long a held call waits for a decision. `docs/open-questions.md` Q1 leaves the
# number open until the connector round trip is measured.
APPROVAL_TTL = timedelta(minutes=30)


class ApprovalNotFound(RuntimeError):
    """No approval with that id exists in this project."""


class ApprovalNotPending(RuntimeError):
    """The approval was already decided."""


class ApprovalExpired(RuntimeError):
    """The approval expired before the decision."""


class ApprovalHashMismatch(RuntimeError):
    """The decision does not name the arguments that were held."""


class ApprovalSelfDecision(RuntimeError):
    """The requesting user tried to decide their own request."""


def _is_expired(expires_at: datetime, now: datetime) -> bool:
    # SQLite returns naive datetimes; the database stores UTC.
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at <= now


async def create_request(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    tool_call_id: uuid.UUID,
    args_hash: str,
    requested_by: uuid.UUID | None = None,
    ttl: timedelta = APPROVAL_TTL,
    now: datetime | None = None,
) -> Approval:
    """Create one pending approval for a held call.

    A tool call has at most one approval, so a repeat returns the existing row.
    """
    existing = await find_approval_for_tool_call(
        session, project_id=project_id, tool_call_id=tool_call_id
    )
    if existing is not None:
        return existing
    created_at = now or datetime.now(UTC)
    return await create_approval(
        session,
        project_id=project_id,
        tool_call_id=tool_call_id,
        args_hash=args_hash,
        expires_at=created_at + ttl,
        requested_by=requested_by,
    )


def approval_out(approval: Approval) -> dict[str, Any]:
    return {
        "id": str(approval.id),
        "status": approval.status,
        "expires_at": approval.expires_at.isoformat(),
    }


async def decide_approval(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    approval_id: uuid.UUID,
    decider_id: uuid.UUID,
    decision: str,
    args_hash: str,
    secret: bytes,
    comment: str | None = None,
    now: datetime | None = None,
) -> tuple[Approval, dict[str, Any] | None]:
    """Approve or refuse one request. An approval issues an exception authorization."""
    approval = await get_approval(session, project_id=project_id, approval_id=approval_id)
    if approval is None:
        raise ApprovalNotFound("approval not found")
    current = now or datetime.now(UTC)
    if approval.status != "pending":
        raise ApprovalNotPending("this approval was already decided")
    if _is_expired(approval.expires_at, current):
        approval.status = "expired"
        await session.commit()
        raise ApprovalExpired("this approval has expired")
    if approval.requested_by is not None and approval.requested_by == decider_id:
        raise ApprovalSelfDecision("the requester cannot decide their own request")
    if approval.args_hash != args_hash:
        raise ApprovalHashMismatch("the arguments do not match the held call")

    approval.decider_id = decider_id
    approval.decided_at = current
    approval.comment = comment
    approval.status = "approved" if decision == "approve" else "refused"

    exception: dict[str, Any] | None = None
    if decision == "approve":
        tool_call = await get_tool_call(
            session, project_id=project_id, tool_call_id=approval.tool_call_id
        )
        if tool_call is None:
            raise ApprovalNotFound("the held tool call is gone")
        expires_at = approval.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        issued = issue_authorization(
            secret=secret,
            project_id=project_id,
            agent_id=tool_call.agent_id,
            tool_call_id=tool_call.id,
            tool=tool_call.tool_name,
            arguments_hash=tool_call.arguments_hash,
            kind="exception",
            approval_id=approval.id,
            ttl=expires_at - current,
            now=current,
        )
        session.add(
            ToolAuthorization(
                project_id=project_id,
                tool_call_id=tool_call.id,
                agent_id=tool_call.agent_id,
                arguments_hash=tool_call.arguments_hash,
                nonce=issued.nonce,
                kind=issued.kind,
                approval_id=approval.id,
                key_id="k1",
                issued_at=issued.issued_at,
                expires_at=issued.expires_at,
                status="issued",
            )
        )
        exception = issued.to_response()
    await session.commit()
    return approval, exception


__all__ = [
    "APPROVAL_TTL",
    "ApprovalExpired",
    "ApprovalHashMismatch",
    "ApprovalNotPending",
    "ApprovalNotFound",
    "ApprovalSelfDecision",
    "approval_out",
    "create_request",
    "decide_approval",
]
