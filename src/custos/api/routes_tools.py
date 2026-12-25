"""Tool API: `POST /v1/tools/consume`.

The connector authenticates with its project key and burns the authorization that the
gate issued. Consumption is atomic and one-shot. A second consume, a changed argument
hash and an expired token are all refused.
"""

from __future__ import annotations

import os
import re
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from custos.api.auth import require_project
from custos.api.helpers import error_response
from custos.api.schemas import ConnectorInvokeRequest, ToolConsumeRequest, ToolReportRequest
from custos.core.authorizations import (
    AuthorizationExpired,
    AuthorizationInvalid,
    AuthorizationMismatch,
    AuthorizationReplay,
    authorization_key,
    consume_authorization,
)
from custos.core.bypass import report_execution
from custos.core.connectors import (
    Connector,
    ConnectorRefused,
    ConnectorUnavailable,
    invoke,
)
from custos.core.context import ProjectContext
from custos.core.gate import hash_arguments
from custos.storage.repositories import get_tool_server_by_name

router = APIRouter(prefix="/v1/tools", tags=["tools"])


def _credential(ref: str) -> str:
    """Read one server credential from the environment by its reference name."""
    name = "CUSTOS_TOOL_CREDENTIAL_" + re.sub(r"[^A-Z0-9]", "_", ref.upper())
    return os.environ.get(name, "")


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


@router.post("/invoke")
async def invoke_tool(
    payload: ConnectorInvokeRequest,
    request: Request,
    project: Annotated[ProjectContext, Depends(require_project)],
) -> JSONResponse:
    """Run one action through a connector after it consumes the authorization."""
    secret = authorization_key(request.app.state.settings)
    db = request.app.state.db
    async with db.session() as session:
        server = await get_tool_server_by_name(
            session, project_id=project.project_id, name=payload.server
        )
        if server is None:
            return error_response(
                404, "Tool server not found.", "not_found", "invalid_request_error"
            )
        if server.approval_state != "approved":
            return error_response(
                409,
                "The tool server is not approved.",
                "server_not_approved",
                "invalid_request_error",
            )
        settings = request.app.state.settings
        connector = Connector(
            server_name=server.name,
            credential=_credential(server.credential_ref),
            url=server.url,
            transport=settings.tool_transport,
        )
        try:
            result = await invoke(
                session,
                project_id=project.project_id,
                connector=connector,
                tool=payload.tool,
                arguments=payload.arguments,
                arguments_hash=hash_arguments(payload.arguments),
                authorization=payload.authorization,
                secret=secret,
            )
        except ConnectorRefused as exc:
            return error_response(403, str(exc), exc.code, "invalid_request_error")
        except ConnectorUnavailable as exc:
            return error_response(502, str(exc), "server_error", "server_error")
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
    return JSONResponse(result)


@router.post("/report", status_code=202)
async def report_tool_execution(
    payload: ToolReportRequest,
    request: Request,
    project: Annotated[ProjectContext, Depends(require_project)],
) -> JSONResponse:
    """Match a reported execution to a consumed authorization."""
    db = request.app.state.db
    async with db.session() as session:
        result = await report_execution(
            session,
            project_id=project.project_id,
            execution_id=payload.execution_id,
            tool=payload.tool,
        )
        await session.commit()
    return JSONResponse(
        {
            "recorded": result.recorded,
            "bypass": result.bypass,
            "reason": result.reason,
        },
        status_code=202,
    )
