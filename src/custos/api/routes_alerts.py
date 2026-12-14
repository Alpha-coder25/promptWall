"""Admin alerts: list the project's alerts and acknowledge one.

Every read role may list alerts. Acknowledge needs an Analyst or higher. Alerts are
scoped to the caller's project, so another tenant's alerts return 404.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse

from custos.api.auth import UserContext, require_role
from custos.api.helpers import error_response
from custos.core.alerts import acknowledge_alert
from custos.core.rbac import ANALYST_ROLES, VIEW_ROLES
from custos.core.webhooks import deliver_pending
from custos.storage.repositories import list_alerts

router = APIRouter(prefix="/admin/alerts", tags=["alerts"])


def _iso(value: datetime | None) -> str | None:
    """SQLite returns naive datetimes; the API always speaks UTC."""
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.isoformat()


def _alert_out(alert: Any) -> dict[str, Any]:
    return {
        "id": str(alert.id),
        "project_id": str(alert.project_id),
        "severity": alert.severity,
        "type": alert.type,
        "ref_type": alert.ref_type,
        "ref_id": str(alert.ref_id) if alert.ref_id else None,
        "dedupe_key": alert.dedupe_key,
        "status": alert.status,
        "acknowledged_by": str(alert.acknowledged_by) if alert.acknowledged_by else None,
        "acknowledged_at": _iso(alert.acknowledged_at),
        "created_at": _iso(alert.created_at),
    }


@router.get("")
async def list_alerts_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
    severity: Annotated[str | None, Query(pattern="^(low|medium|high|critical)$")] = None,
    status: Annotated[str | None, Query(pattern="^(open|acknowledged)$")] = None,
    cursor: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        alerts = await list_alerts(
            session,
            project_id=user.project_id,
            severity=severity,
            status=status,
            limit=limit,
        )
        return JSONResponse(
            {"alerts": [_alert_out(alert) for alert in alerts], "next_cursor": None}
        )


@router.post("/dispatch")
async def dispatch_alerts_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*ANALYST_ROLES))],
) -> JSONResponse:
    """Send the project's pending alerts to the webhook now."""
    db = request.app.state.db
    settings = request.app.state.settings
    async with db.session() as session:
        result = await deliver_pending(session, settings, project_id=user.project_id, limit=50)
        await session.commit()
        return JSONResponse(result)


@router.post("/{alert_id}/acknowledge")
async def acknowledge_alert_endpoint(
    alert_id: uuid.UUID,
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*ANALYST_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        alert = await acknowledge_alert(
            session, project_id=user.project_id, alert_id=alert_id, user_id=user.id
        )
        if alert is None:
            return error_response(404, "Alert not found.", "not_found", "invalid_request_error")
        await session.commit()
        return JSONResponse({"alert": _alert_out(alert)})
