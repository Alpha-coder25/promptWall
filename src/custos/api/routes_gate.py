"""Gate API: `POST /v1/gate/check`.

The caller is an agent, authenticated by its agent key. The gate decides and records
the call in one transaction. An allowed call gets no authorization token yet; Day 6
adds signed single-use authorizations.

`Idempotency-Key` is accepted but not enforced yet; a repeat call is decided again.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from custos.api.auth import AgentContext, require_agent
from custos.api.helpers import error_response
from custos.api.schemas import GateCheckRequest
from custos.core.gate import CallContext, GateCall, GateRecordingError, check_action

router = APIRouter(prefix="/v1/gate", tags=["gate"])


@router.post("/check")
async def check_gate(
    payload: GateCheckRequest,
    request: Request,
    agent: Annotated[AgentContext, Depends(require_agent)],
) -> JSONResponse:
    db = request.app.state.db
    call = GateCall(
        tool=payload.tool,
        arguments=payload.arguments,
        requester_external_id=payload.requester.external_id,
        operator_role=payload.requester.operator_role,
        asserted_by=payload.requester.asserted_by,
        task_id=payload.task.task_id,
        task_scope=tuple(payload.task.scope),
        context=CallContext(
            untrusted_content=payload.context.untrusted_content,
            request_id=payload.context.request_id,
            data_scope=tuple(payload.context.data_scope),
        ),
    )
    try:
        async with db.session() as session:
            outcome = await check_action(
                session,
                project_id=agent.project_id,
                agent_id=agent.agent_id,
                call=call,
            )
    except GateRecordingError:
        # Fail closed: no record means no decision.
        return error_response(
            503,
            "The gate cannot record this decision. The call is refused.",
            "inspection_unavailable",
            "server_error",
        )

    return JSONResponse(
        {
            "decision": outcome.decision,
            "reason": outcome.reason,
            "tool_call_id": str(outcome.tool_call_id),
            "matched_rule_ids": outcome.matched_rule_ids,
            "authorization": None,
            "approval_request": None,
        }
    )
