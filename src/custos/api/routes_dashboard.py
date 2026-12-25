"""Live dashboard aggregate for the console overview.

Every number comes from this project's rows (requests, detections, tool calls,
approvals, alerts, agents, tools). When the project has no activity the response
says so with `has_activity: false` and zero counts. Nothing here is sample data.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from custos.api.auth import UserContext, require_role
from custos.core.rbac import VIEW_ROLES
from custos.storage.models import (
    Agent,
    Alert,
    Approval,
    Detection,
    RequestRecord,
    ToolCall,
    ToolDefinition,
)

router = APIRouter(prefix="/admin", tags=["dashboard"])

RISK_BUCKETS = ("0-20", "21-40", "41-60", "61-80", "81-100")


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _iso(value: datetime | None) -> str | None:
    return _utc(value).isoformat() if value is not None else None


def _risk_bucket(score: float) -> str:
    # final_score is a 0..1 risk probability.
    percent = max(0.0, min(100.0, score * 100.0))
    for index, label in enumerate(RISK_BUCKETS):
        if percent <= (index + 1) * 20:
            return label
    return RISK_BUCKETS[-1]


def _category_label(category: str) -> str:
    return category.replace("_", " ").title()


async def _load(
    session: AsyncSession, project_id: Any
) -> tuple[
    list[RequestRecord],
    list[Detection],
    list[ToolCall],
    list[Approval],
    list[Alert],
    list[Agent],
    int,
]:
    requests = list(
        (
            await session.execute(
                select(RequestRecord)
                .where(RequestRecord.project_id == project_id)
                .order_by(RequestRecord.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    detections = list(
        (
            await session.execute(
                select(Detection)
                .join(RequestRecord, Detection.request_id == RequestRecord.id)
                .where(RequestRecord.project_id == project_id)
                .order_by(Detection.id)
            )
        )
        .scalars()
        .all()
    )
    tool_calls = list(
        (
            await session.execute(
                select(ToolCall)
                .where(ToolCall.project_id == project_id)
                .order_by(ToolCall.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    approvals = list(
        (
            await session.execute(
                select(Approval)
                .where(Approval.project_id == project_id)
                .order_by(Approval.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    alerts = list(
        (
            await session.execute(
                select(Alert)
                .where(Alert.project_id == project_id)
                .order_by(Alert.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    agents = list(
        (
            await session.execute(
                select(Agent)
                .where(Agent.project_id == project_id)
                .order_by(Agent.name)
            )
        )
        .scalars()
        .all()
    )
    tool_count = len(
        (
            await session.execute(
                select(ToolDefinition.id).where(ToolDefinition.project_id == project_id)
            )
        )
        .scalars()
        .all()
    )
    return requests, detections, tool_calls, approvals, alerts, agents, tool_count


@router.get("/dashboard")
async def dashboard_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        requests, detections, tool_calls, approvals, alerts, agents, tool_count = (
            await _load(session, user.project_id)
        )

    now = datetime.now(UTC)
    by_request: dict[Any, list[Detection]] = defaultdict(list)
    for detection in detections:
        by_request[detection.request_id].append(detection)

    allowed = sum(1 for item in requests if item.decision == "allow")
    sanitized = sum(1 for item in requests if item.decision == "sanitize")
    blocked = sum(1 for item in requests if item.decision == "block")
    threat_requests = sum(1 for item in requests if by_request.get(item.id))
    pending_approvals = sum(1 for item in approvals if item.status == "pending")
    open_alerts = sum(1 for item in alerts if item.status == "open")
    tool_allowed = sum(1 for call in tool_calls if call.decision == "allow")
    tool_denied = sum(1 for call in tool_calls if call.decision == "deny")
    tool_needs_approval = sum(1 for call in tool_calls if call.decision == "needs_approval")

    has_activity = bool(
        requests or detections or tool_calls or approvals or alerts
    )

    # Last 24 hours, one bucket per hour (UTC).
    end_hour = now.replace(minute=0, second=0, microsecond=0)
    start_hour = end_hour - timedelta(hours=23)
    buckets: dict[str, dict[str, Any]] = {
        (start_hour + timedelta(hours=offset)).strftime("%H:00"): {
            "time": (start_hour + timedelta(hours=offset)).strftime("%H:00"),
            "requests": 0,
            "threats": 0,
            "blocked": 0,
        }
        for offset in range(24)
    }
    for item in requests:
        stamp = _utc(item.created_at)
        if stamp < start_hour or stamp > end_hour + timedelta(hours=1):
            continue
        bucket = buckets.get(stamp.replace(minute=0, second=0, microsecond=0).strftime("%H:00"))
        if bucket is None:
            continue
        bucket["requests"] += 1
        if by_request.get(item.id):
            bucket["threats"] += 1
        if item.decision == "block":
            bucket["blocked"] += 1
    timeline = list(buckets.values())

    category_counts: Counter[str] = Counter()
    for detection in detections:
        category_counts[_category_label(detection.category)] += 1
    categories = [
        {"name": name, "value": count}
        for name, count in sorted(category_counts.items(), key=lambda pair: (-pair[1], pair[0]))
    ]

    risk_buckets = [
        {"bucket": label, "count": 0}
        for label in RISK_BUCKETS
    ]
    risk_index = {label: index for index, label in enumerate(RISK_BUCKETS)}
    for item in requests:
        if item.final_score is not None:
            risk_buckets[risk_index[_risk_bucket(item.final_score)]]["count"] += 1

    enforcement = [
        {"decision": "Allow", "count": allowed},
        {"decision": "Sanitize", "count": sanitized},
        {"decision": "Block", "count": blocked},
    ]

    agent_calls: Counter[Any] = Counter()
    agent_denied: Counter[Any] = Counter()
    agent_last: dict[Any, datetime] = {}
    agent_names: dict[Any, str] = {agent.id: agent.name for agent in agents}
    for call in tool_calls:
        agent_calls[call.agent_id] += 1
        if call.decision == "deny":
            agent_denied[call.agent_id] += 1
        stamp = _utc(call.created_at)
        previous = agent_last.get(call.agent_id)
        if previous is None or stamp > previous:
            agent_last[call.agent_id] = stamp
    agent_rows = [
        {
            "id": str(agent.id),
            "name": agent.name,
            "owner": agent.owner,
            "environment": agent.environment,
            "status": agent.status,
            "toolCalls": agent_calls.get(agent.id, 0),
            "denied": agent_denied.get(agent.id, 0),
            "lastActivity": _iso(agent_last.get(agent.id)),
        }
        for agent in agents
    ]

    # Recent events: merge requests, tool calls, approvals and alerts.
    call_by_id = {call.id: call for call in tool_calls}
    recent: list[dict[str, Any]] = []
    for item in requests[:20]:
        found = by_request.get(item.id, [])
        labels = sorted({_category_label(det.category) for det in found})
        if item.decision == "block":
            severity = "high"
        elif item.decision == "sanitize" or found:
            severity = "medium"
        else:
            severity = "low"
        title = (
            f"Detected {', '.join(labels)}" if labels else "Model request inspected"
        )
        if item.decision == "block":
            title += " - blocked"
        elif item.decision == "sanitize":
            title += " - sanitized"
        recent.append(
            {
                "id": f"req-{item.id}",
                "kind": "request",
                "severity": severity,
                "title": title,
                "detail": f"decision={item.decision}, score="
                f"{round((item.final_score or 0) * 100)}/100, {item.latency_ms}ms",
                "time": _iso(item.created_at),
                "status": "resolved" if item.decision != "block" else "open",
            }
        )
    for call in tool_calls[:20]:
        recent.append(
            {
                "id": f"tool-{call.id}",
                "kind": "tool",
                "severity": (
                    "high" if call.decision == "deny" else
                    "medium" if call.decision == "needs_approval" else "low"
                ),
                "title": f"{agent_names.get(call.agent_id, 'agent')} called {call.tool_name}",
                "detail": f"decision={call.decision}. {call.reason}",
                "time": _iso(call.created_at),
                "status": (
                    "open" if call.decision in ("deny", "needs_approval", "error")
                    else "resolved"
                ),
            }
        )
    for approval in approvals[:20]:
        call = call_by_id.get(approval.tool_call_id)
        recent.append(
            {
                "id": f"approval-{approval.id}",
                "kind": "approval",
                "severity": "medium" if approval.status == "pending" else "low",
                "title": f"Approval {approval.status}: "
                f"{call.tool_name if call is not None else 'tool call'}",
                "detail": approval.comment or "Waiting for an Approver decision."
                if approval.status == "pending"
                else approval.comment or "",
                "time": _iso(approval.created_at),
                "status": "open" if approval.status == "pending" else "resolved",
            }
        )
    for alert in alerts[:20]:
        recent.append(
            {
                "id": f"alert-{alert.id}",
                "kind": "alert",
                "severity": alert.severity,
                "title": f"Alert: {alert.type}",
                "detail": f"status={alert.status}",
                "time": _iso(alert.created_at),
                "status": "open" if alert.status == "open" else "resolved",
            }
        )
    recent.sort(key=lambda row: row["time"] or "", reverse=True)

    return JSONResponse(
        {
            "generated_at": now.isoformat(),
            "has_activity": has_activity,
            "counts": {
                "requests": len(requests),
                "allowed": allowed,
                "sanitized": sanitized,
                "blocked": blocked,
                "detections": len(detections),
                "threat_requests": threat_requests,
                "tool_calls": len(tool_calls),
                "tool_allowed": tool_allowed,
                "tool_denied": tool_denied,
                "tool_needs_approval": tool_needs_approval,
                "approvals_total": len(approvals),
                "approvals_pending": pending_approvals,
                "alerts_total": len(alerts),
                "alerts_open": open_alerts,
                "agents": len(agents),
                "tools": tool_count,
            },
            "timeline": timeline,
            "categories": categories,
            "risk_buckets": risk_buckets,
            "enforcement": enforcement,
            "agents": agent_rows,
            "recent_events": recent[:25],
        }
    )
