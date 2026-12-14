"""Bypass detection: match a reported execution to a consumed authorization.

A connector calls `POST /v1/tools/report` after it acts. The report carries the
`execution_id` that `POST /v1/tools/consume` returned. The platform then checks that
the execution belongs to a consumed authorization for the same tool.

A report with no matching authorization, or with an authorization that was never
consumed, is a bypass. The platform writes one alert. It cannot undo the action.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from custos.core.alerts import raise_alert
from custos.storage.repositories import get_authorization_by_execution, get_tool_call


@dataclass(frozen=True)
class ReportResult:
    recorded: bool
    bypass: bool
    reason: str


async def report_execution(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    execution_id: uuid.UUID,
    tool: str,
) -> ReportResult:
    """Record one reported execution. Does not commit; the caller commits."""
    authorization = await get_authorization_by_execution(
        session, project_id=project_id, execution_id=execution_id
    )
    if authorization is None:
        await raise_alert(
            session,
            project_id=project_id,
            severity="critical",
            alert_type="tool_execution_without_authorization",
            ref_type="execution",
            ref_id=execution_id,
            dedupe_key=f"tool_bypass:{execution_id}",
        )
        return ReportResult(
            recorded=False,
            bypass=True,
            reason="No authorization matches this execution.",
        )

    if authorization.status != "consumed":
        await raise_alert(
            session,
            project_id=project_id,
            severity="critical",
            alert_type="tool_execution_without_consume",
            ref_type="execution",
            ref_id=execution_id,
            dedupe_key=f"tool_bypass:{execution_id}",
        )
        return ReportResult(
            recorded=False,
            bypass=True,
            reason="The authorization was not consumed before execution.",
        )

    call = await get_tool_call(
        session, project_id=project_id, tool_call_id=authorization.tool_call_id
    )
    if call is None or call.tool_name != tool:
        return ReportResult(
            recorded=False,
            bypass=False,
            reason="The execution does not match the authorized tool.",
        )

    if authorization.executed_at is None:
        authorization.executed_at = datetime.now(UTC)
        await session.flush()
    return ReportResult(
        recorded=True,
        bypass=False,
        reason="The execution matches a consumed authorization.",
    )


__all__ = ["ReportResult", "report_execution"]
