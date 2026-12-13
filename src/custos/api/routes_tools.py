"""Tool API: `POST /v1/tools/consume`.

The connector authenticates with its project key and burns the authorization that the
gate issued. Consumption is atomic and one-shot. A second consume, a changed argument
hash and an expired token are all refused.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from custos.api.auth import require_project
from custos.api.helpers import error_response
from custos.api.schemas import ToolConsumeRequest
from custos.core.authorizations import (
    AuthorizationExpired,
    AuthorizationInvalid,
    AuthorizationMismatch,
    AuthorizationReplay,
    authorization_key,
    consume_authorization,
)
from custos.core.context import ProjectContext

router = APIRouter(prefix="/v1/tools", tags=["tools"])


@router.post("/consume")
async def consume_tool(
    payload: ToolConsumeRequest,
    request: Request,
    project: Annotated[ProjectContext, Depends(require_project)],
) -> JSONResponse:
    secret = authorization_key(request.app.state.settings)
    db = request.app.state.db
    try:
        async with db.session() as session:
            consumed_at, execution_id = await consume_authorization(
                session,
                project_id=project.project_id,
                token=payload.authorization,
                tool=payload.tool,
                arguments_hash=payload.arguments_hash,
                secret=secret,
            )
    except AuthorizationInvalid:
        return error_response(
            401,
            "The authorization is not valid.",
            "invalid_api_key",
            "authentication_error",
        )
    except AuthorizationExpired:
        return error_response(
            410,
            "The authorization has expired.",
            "expired",
            "invalid_request_error",
        )
    except (AuthorizationReplay, AuthorizationMismatch):
        return error_response(
            409,
            "The authorization cannot be consumed for this request.",
            "conflict",
            "invalid_request_error",
        )

    return JSONResponse(
        {
            "consumed_at": consumed_at.isoformat(),
            "execution_id": str(execution_id),
        }
    )
