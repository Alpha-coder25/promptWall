"""Gate API: `POST /v1/gate/check`.

The caller is an agent, authenticated by its agent key. The gate decides and records
the call in one transaction. An allowed call also gets a signed single-use
authorization, which the connector burns at `POST /v1/tools/consume`.

`Idempotency-Key` is required. A repeat of the same request returns the first decision
with `X-Custos-Replay: true` and records no second call. A changed request under the
same key returns 409 `conflict`.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from custos.api.auth import AgentContext, require_agent
from custos.api.helpers import error_response
from custos.api.schemas import GateCheckRequest
from custos.core.authorizations import authorization_key
from custos.core.gate import (
    CallContext,
    GateCall,
    GateRecordingError,
    IdempotencyConflict,
    check_action,
)

router = APIRouter(prefix="/v1/gate", tags=["gate"])


@router.post("/check")
async def check_gate(
    payload: GateCheckRequest,
    request: Request,
    agent: Annotated[AgentContext, Depends(require_agent)],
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

    db = request.app.state.db
    secret = authorization_key(request.app.state.settings)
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
            source_server=payload.context.source_server,
        ),
    )
    try:
        async with db.session() as session:
            outcome = await check_action(
                session,
                project_id=agent.project_id,
                agent_id=agent.agent_id,
                call=call,
                idempotency_key=idempotency_key,
                authorization_secret=secret,
            )
    except IdempotencyConflict:
        return error_response(
            409,
            "This Idempotency-Key was used for a different request.",
            "conflict",
            "invalid_request_error",
        )
    except GateRecordingError:
        # Fail closed: no record means no decision.
        return error_response(
            503,
            "The gate cannot record this decision. The call is refused.",
            "inspection_unavailable",
            "server_error",
        )

    headers = {"X-Custos-Replay": "true"} if outcome.replayed else None
    return JSONResponse(outcome.to_response(), headers=headers)
