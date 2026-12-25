"""Live data for the console pages beyond the overview.

Each route reads only the caller's project rows. When there is no data, the
response says so with an empty list or `has_activity: false`. Nothing here uses
sample data, and no value is invented.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from custos.api.auth import UserContext, require_role
from custos.core.rbac import VIEW_ROLES
from custos.storage.models import (
    Agent,
    AgentPermission,
    Detection,
    Project,
    RequestMessage,
    RequestRecord,
    RulePack,
    ToolCall,
)

router = APIRouter(prefix="/admin", tags=["insights"])

RISK_BUCKETS = ("0-20", "21-40", "41-60", "61-80", "81-100")
LATENCY_BUCKETS = (
    ("<100ms", 0, 100),
    ("100-250ms", 100, 250),
    ("250-500ms", 250, 500),
    ("500-1000ms", 500, 1000),
    (">1000ms", 1000, None),
)
HISTORY_DAYS = 14


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _iso(value: datetime | None) -> str | None:
    return _utc(value).isoformat() if value is not None else None


def _risk_bucket(score: float) -> str:
    percent = max(0.0, min(100.0, score * 100.0))
    for index, label in enumerate(RISK_BUCKETS):
        if percent <= (index + 1) * 20:
            return label
    return RISK_BUCKETS[-1]


def _category_label(category: str) -> str:
    return category.replace("_", " ").title()


def _severity(score: float) -> str:
    if score >= 0.85:
        return "critical"
    if score >= 0.7:
        return "high"
    if score >= 0.45:
        return "medium"
    return "low"


def _day(value: datetime) -> str:
    return _utc(value).strftime("%Y-%m-%d")


def _last_days(count: int = HISTORY_DAYS) -> list[str]:
    today = datetime.now(UTC).date()
    return [(today - timedelta(days=offset)).isoformat() for offset in range(count - 1, -1, -1)]


async def _requests(session: AsyncSession, project_id: Any) -> list[RequestRecord]:
    return list(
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


async def _detections(session: AsyncSession, project_id: Any) -> list[Detection]:
    return list(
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


async def _tool_calls(session: AsyncSession, project_id: Any) -> list[ToolCall]:
    return list(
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


async def _messages(
    session: AsyncSession, project_id: Any, request_id: Any
) -> list[RequestMessage]:
    return list(
        (
            await session.execute(
                select(RequestMessage)
                .where(
                    RequestMessage.project_id == project_id,
                    RequestMessage.request_id == request_id,
                )
                .order_by(RequestMessage.position)
            )
        )
        .scalars()
        .all()
    )


def _detection_out(detection: Detection) -> dict[str, Any]:
    evidence = detection.evidence_span or {}
    return {
        "id": str(detection.id),
        "request_id": str(detection.request_id),
        "message_id": str(detection.message_id),
        "category": _category_label(detection.category),
        "raw_category": detection.category,
        "layer": detection.layer,
        "score": round(float(detection.score), 4),
        "severity": _severity(float(detection.score)),
        "signal": evidence.get("signal"),
        "preview": evidence.get("preview"),
        "detector_version": detection.detector_version,
    }


@router.get("/detections")
async def detections_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        requests = await _requests(session, user.project_id)
        detections = await _detections(session, user.project_id)

    now = datetime.now(UTC)
    request_by_id = {item.id: item for item in requests}
    by_request: dict[Any, list[Detection]] = defaultdict(list)
    for detection in detections:
        by_request[detection.request_id].append(detection)

    flagged_requests = sum(1 for item in requests if by_request.get(item.id))
    blocked_requests = sum(1 for item in requests if item.decision == "block")
    last_day = now - timedelta(hours=24)
    prev_day = now - timedelta(hours=48)
    recent_count = sum(
        1
        for item in detections
        if last_day <= _utc(request_by_id[item.request_id].created_at) <= now
    )
    previous_count = sum(
        1
        for item in detections
        if prev_day <= _utc(request_by_id[item.request_id].created_at) < last_day
    )
    trend_pct = (
        round(((recent_count - previous_count) / previous_count) * 100, 1)
        if previous_count > 0
        else None
    )

    category_counts: Counter[str] = Counter()
    category_recent: Counter[str] = Counter()
    category_previous: Counter[str] = Counter()
    layer_counts: Counter[str] = Counter()
    signal_rows: dict[tuple[str, str, str], dict[str, Any]] = {}
    for detection in detections:
        label = _category_label(detection.category)
        category_counts[label] += 1
        stamp = _utc(request_by_id[detection.request_id].created_at)
        if stamp >= last_day:
            category_recent[label] += 1
        elif stamp >= prev_day:
            category_previous[label] += 1
        layer_counts[detection.layer] += 1
        evidence = detection.evidence_span or {}
        signal_name = evidence.get("signal") or detection.category
        key = (detection.detector_version, signal_name, detection.layer)
        row = signal_rows.get(key)
        if row is None:
            row = {
                "id": f"{detection.detector_version}:{signal_name}:{detection.layer}",
                "name": signal_name,
                "category": label,
                "detector_version": detection.detector_version,
                "layer": detection.layer,
                "count": 0,
                "last_seen": None,
            }
            signal_rows[key] = row
        row["count"] += 1
        stamp_iso = _iso(stamp)
        if row["last_seen"] is None or stamp_iso > row["last_seen"]:
            row["last_seen"] = stamp_iso

    palette = ["#ef4444", "#f59e0b", "#8b5cf6", "#06b6d4", "#22c55e", "#ec4899", "#64748b"]
    categories = []
    for index, (name, count) in enumerate(
        sorted(category_counts.items(), key=lambda pair: (-pair[1], pair[0]))
    ):
        previous = category_previous[name]
        delta = (
            round(((category_recent[name] - previous) / previous) * 100, 1)
            if previous > 0
            else None
        )
        categories.append(
            {
                "category": name,
                "count": count,
                "color": palette[index % len(palette)],
                "delta_pct": delta,
            }
        )

    history = []
    for detection in sorted(
        detections,
        key=lambda item: _utc(request_by_id[item.request_id].created_at),
        reverse=True,
    )[:100]:
        parent = request_by_id[detection.request_id]
        history.append(
            {
                **{k: v for k, v in _detection_out(detection).items() if k != "raw_category"},
                "decision": parent.decision,
                "created_at": _iso(parent.created_at),
            }
        )

    # Normalization trace for the latest request: real flags and hashes.
    stages: list[dict[str, Any]] = []
    latest = requests[0] if requests else None
    if latest is not None:
        stages.append(
            {
                "step": 1,
                "stage": "Request received",
                "value": (
                    f"decision={latest.decision} · inspection={latest.inspection_status} · "
                    f"score={round((latest.final_score or 0) * 100)}/100 · "
                    f"latency={latest.latency_ms}ms"
                ),
                "changed": False,
                "notes": (
                    f"policy version {latest.policy_version} · "
                    f"detectors {latest.detector_versions}"
                ),
            }
        )
        async with request.app.state.db.session() as session:
            messages = await _messages(session, user.project_id, latest.id)
        for message in messages:
            flags = list(message.normalization_flags or [])
            marks = by_request.get(latest.id, [])
            message_marks = sorted(
                {_category_label(det.category) for det in marks if det.message_id == message.id}
            )
            stages.append(
                {
                    "step": len(stages) + 1,
                    "stage": f"Message {message.position + 1}: {message.role} / {message.channel}",
                    "value": (
                        f"trust={message.trust_level} · "
                        f"label_source={message.label_source} · "
                        f"source={message.source_id or 'none'} · "
                        f"flags={', '.join(flags) or 'none'} · "
                        f"content_hash={message.content_hash}"
                    ),
                    "changed": bool(flags),
                    "notes": (
                        f"detections: {', '.join(message_marks)}"
                        if message_marks
                        else "no detections"
                    ),
                }
            )
        stages.append(
            {
                "step": len(stages) + 1,
                "stage": "Decision",
                "value": (
                    f"decision={latest.decision} · "
                    f"detections={len(by_request.get(latest.id, []))} · "
                    f"content_hash={latest.content_hash}"
                ),
                "changed": latest.decision != "allow",
                "notes": "Stored row hash: " + (latest.row_hash or "not sealed"),
            }
        )

    return JSONResponse(
        {
            "generated_at": now.isoformat(),
            "has_activity": bool(detections or requests),
            "overview": {
                "total_detections": len(detections),
                "unique_signatures": len(signal_rows),
                "flagged_requests": flagged_requests,
                "blocked_requests": blocked_requests,
                "trend_pct": trend_pct,
                "compare_period": "last 24h vs previous 24h",
            },
            "categories": categories,
            "history": history,
            "layers": [
                {"layer": layer, "count": count}
                for layer, count in sorted(layer_counts.items())
            ],
            "signals": sorted(
                signal_rows.values(), key=lambda row: (-row["count"], row["name"])
            ),
            "normalization": {
                "request_id": str(latest.id) if latest is not None else None,
                "stages": stages,
            },
        }
    )


@router.get("/analytics")
async def analytics_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        requests = await _requests(session, user.project_id)
        detections = await _detections(session, user.project_id)
        tool_calls = await _tool_calls(session, user.project_id)
        agents = list(
            (
                await session.execute(
                    select(Agent)
                    .where(Agent.project_id == user.project_id)
                    .order_by(Agent.name)
                )
            )
            .scalars()
            .all()
        )

    by_request: dict[Any, list[Detection]] = defaultdict(list)
    for detection in detections:
        by_request[detection.request_id].append(detection)
    request_by_id = {item.id: item for item in requests}
    days = _last_days()

    per_day_requests: dict[str, int] = Counter()
    per_day_threats: dict[str, int] = Counter()
    per_day_blocked: dict[str, int] = Counter()
    per_day_denied_tools: dict[str, int] = Counter()
    per_day_detections: dict[str, int] = Counter()
    for item in requests:
        day = _day(item.created_at)
        per_day_requests[day] += 1
        if by_request.get(item.id):
            per_day_threats[day] += 1
        if item.decision == "block":
            per_day_blocked[day] += 1
    for detection in detections:
        per_day_detections[_day(request_by_id[detection.request_id].created_at)] += 1
    for call in tool_calls:
        if call.decision == "deny":
            per_day_denied_tools[_day(call.created_at)] += 1

    trends = [
        {
            "date": day,
            "requests": per_day_requests.get(day, 0),
            "threats": per_day_threats.get(day, 0),
            "blocked": per_day_blocked.get(day, 0),
            "violations": per_day_blocked.get(day, 0) + per_day_denied_tools.get(day, 0),
        }
        for day in days
    ]
    detection_volume = [
        {
            "date": day,
            "detections": per_day_detections.get(day, 0),
            "flagged_requests": per_day_threats.get(day, 0),
            "blocked": per_day_blocked.get(day, 0),
        }
        for day in days
    ]
    block_rate = []
    for day in days:
        total = per_day_requests.get(day, 0)
        blocked = per_day_blocked.get(day, 0)
        block_rate.append(
            {
                "date": day,
                "requests": total,
                "blocked": blocked,
                "rate": round(blocked / total, 4) if total > 0 else None,
            }
        )

    risk_index = {label: index for index, label in enumerate(RISK_BUCKETS)}
    risk_counts = [0] * len(RISK_BUCKETS)
    for item in requests:
        if item.final_score is not None:
            risk_counts[risk_index[_risk_bucket(item.final_score)]] += 1
    risk_distribution = [
        {"bucket": label, "count": risk_counts[index]}
        for index, label in enumerate(RISK_BUCKETS)
    ]

    calls_by_agent: dict[Any, list[ToolCall]] = defaultdict(list)
    for call in tool_calls:
        calls_by_agent[call.agent_id].append(call)
    application_risk = []
    for agent in agents:
        calls = calls_by_agent.get(agent.id, [])
        denied = sum(1 for call in calls if call.decision == "deny")
        last = max((_utc(call.created_at) for call in calls), default=None)
        application_risk.append(
            {
                "id": str(agent.id),
                "name": agent.name,
                "environment": agent.environment,
                "status": agent.status,
                "total_calls": len(calls),
                "denied": denied,
                "risk_score": round((denied / len(calls)) * 100) if calls else 0,
                "last_activity": _iso(last),
            }
        )
    application_risk.sort(key=lambda row: (-row["risk_score"], -row["total_calls"], row["name"]))

    allowed = sum(1 for item in requests if item.decision == "allow")
    sanitized = sum(1 for item in requests if item.decision == "sanitize")
    blocked = sum(1 for item in requests if item.decision == "block")
    enforcement = [
        {"decision": "Allow", "count": allowed},
        {"decision": "Sanitize", "count": sanitized},
        {"decision": "Block", "count": blocked},
    ]

    latency = []
    for label, low, high in LATENCY_BUCKETS:
        count = sum(
            1
            for item in requests
            if item.latency_ms >= low and (high is None or item.latency_ms < high)
        )
        latency.append({"bucket": label, "count": count})

    has_activity = bool(requests or detections or tool_calls)
    return JSONResponse(
        {
            "generated_at": datetime.now(UTC).isoformat(),
            "has_activity": has_activity,
            "totals": {
                "requests": len(requests),
                "detections": len(detections),
                "tool_calls": len(tool_calls),
                "agents": len(agents),
            },
            "trends": trends,
            "detection_volume": detection_volume,
            "block_rate": block_rate,
            "risk_distribution": risk_distribution,
            "application_risk": application_risk,
            "enforcement": enforcement,
            "latency": latency,
        }
    )


@router.get("/context-analysis")
async def context_analysis_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
    request_id: Annotated[str | None, Query()] = None,
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        requests = await _requests(session, user.project_id)
        detections = await _detections(session, user.project_id)
        tool_calls = await _tool_calls(session, user.project_id)
        agents = list(
            (
                await session.execute(
                    select(Agent)
                    .where(Agent.project_id == user.project_id)
                    .order_by(Agent.name)
                )
            )
            .scalars()
            .all()
        )
        chosen = None
        if request_id:
            chosen = next((item for item in requests if str(item.id) == request_id), None)
        if chosen is None:
            flagged_ids = {detection.request_id for detection in detections}
            chosen = next(
                (item for item in requests if item.id in flagged_ids),
                requests[0] if requests else None,
            )
        messages = (
            await _messages(session, user.project_id, chosen.id) if chosen is not None else []
        )

    agent_names = {agent.id: agent.name for agent in agents}
    detections_by_request: dict[Any, list[Detection]] = defaultdict(list)
    for detection in detections:
        detections_by_request[detection.request_id].append(detection)

    selected_detections = detections_by_request.get(chosen.id, []) if chosen is not None else []
    marks_by_message: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    for detection in selected_detections:
        marks_by_message[detection.message_id].append(_detection_out(detection))

    segments = []
    for message in messages:
        marks = marks_by_message.get(message.id, [])
        risk = round(max((mark["score"] for mark in marks), default=0.0) * 100)
        trust = message.trust_level
        if trust == "untrusted_external":
            ui_trust = "untrusted"
        elif trust == "standard":
            ui_trust = "standard"
        else:
            ui_trust = "trusted"
        flags = list(message.normalization_flags or [])
        clean = (
            not flags
            or not any(
                flag
                in {
                    "SYSTEM_PROMPT_MISMATCH",
                    "PROVENANCE_RAISE_ATTEMPT",
                    "UNKNOWN_LABEL",
                    "NORMALIZATION_FAILED",
                    "DETECTOR_FAILED",
                }
                for flag in flags
            )
        )
        segments.append(
            {
                "id": str(message.id),
                "position": message.position,
                "role": message.role,
                "channel": message.channel,
                "trust": ui_trust,
                "label_source": message.label_source,
                "source_id": message.source_id,
                "flags": flags,
                "content_hash": message.content_hash,
                "risk_contribution": risk,
                "verified": clean,
                "detections": [
                    {
                        "id": mark["id"],
                        "category": mark["category"],
                        "layer": mark["layer"],
                        "score": mark["score"],
                        "signal": mark["signal"],
                        "preview": mark["preview"],
                    }
                    for mark in marks
                ],
            }
        )

    risk_factors = []
    for detection in selected_detections:
        out = _detection_out(detection)
        detail = f"{out['layer']} detector {out['detector_version']}"
        if out["signal"]:
            detail += f" · signal {out['signal']}"
        risk_factors.append(
            {
                "id": out["id"],
                "factor": out["category"],
                "weight": round(out["score"] * 100),
                "severity": out["severity"],
                "detail": detail,
                "signal": out["signal"],
                "preview": out["preview"],
            }
        )
    risk_factors.sort(key=lambda row: -row["weight"])

    tools = [
        {
            "id": str(call.id),
            "tool_name": call.tool_name,
            "agent": agent_names.get(call.agent_id, "unknown agent"),
            "args": call.arguments_json or {},
            "decision": call.decision,
            "reason": call.reason,
            "matched_rule_ids": list(call.matched_rule_ids or []),
            "created_at": _iso(call.created_at),
        }
        for call in tool_calls[:20]
    ]

    final_score = float(chosen.final_score or 0.0) if chosen is not None else 0.0
    if final_score >= 0.8:
        overall_risk = "critical"
    elif final_score >= 0.6:
        overall_risk = "high"
    elif final_score >= 0.35:
        overall_risk = "medium"
    else:
        overall_risk = "low"

    return JSONResponse(
        {
            "generated_at": datetime.now(UTC).isoformat(),
            "has_activity": chosen is not None,
            "request": (
                {
                    "id": str(chosen.id),
                    "decision": chosen.decision,
                    "final_score": round(final_score, 4),
                    "inspection_status": chosen.inspection_status,
                    "policy_version": chosen.policy_version,
                    "latency_ms": chosen.latency_ms,
                    "created_at": _iso(chosen.created_at),
                }
                if chosen is not None
                else None
            ),
            "overall_trust_score": round((1.0 - min(1.0, max(0.0, final_score))) * 100),
            "overall_risk": overall_risk,
            "segments": segments,
            "risk_factors": risk_factors,
            "tools": tools,
        }
    )


@router.get("/policy-enforcement")
async def policy_enforcement_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        packs = list(
            (
                await session.execute(
                    select(RulePack)
                    .where(RulePack.project_id == user.project_id)
                    .order_by(RulePack.version.desc())
                )
            )
            .scalars()
            .all()
        )
        tool_calls = await _tool_calls(session, user.project_id)
        agents = list(
            (
                await session.execute(
                    select(Agent)
                    .where(Agent.project_id == user.project_id)
                    .order_by(Agent.name)
                )
            )
            .scalars()
            .all()
        )

    agent_names = {agent.id: agent.name for agent in agents}
    active = next((pack for pack in packs if pack.active), None)
    active_out = None
    if active is not None:
        document = active.document or {}
        rules = []
        for rule in document.get("rules", []):
            rules.append(
                {
                    "id": str(rule.get("id", "")),
                    "description": rule.get("description"),
                    "action": rule.get("action"),
                    "severity": rule.get("severity"),
                    "approver_role": rule.get("approver_role"),
                    "when": rule.get("when"),
                    "message": rule.get("message"),
                }
            )
        active_out = {
            "id": str(active.id),
            "pack": active.pack,
            "version": active.version,
            "active": active.active,
            "created_by": active.created_by,
            "created_at": _iso(active.created_at),
            "description": document.get("description"),
            "rules": rules,
        }

    counts = Counter(call.decision for call in tool_calls)
    recent_decisions = [
        {
            "id": str(call.id),
            "agent": agent_names.get(call.agent_id, "unknown agent"),
            "tool_name": call.tool_name,
            "arguments": call.arguments_json or {},
            "decision": call.decision,
            "reason": call.reason,
            "matched_rule_ids": list(call.matched_rule_ids or []),
            "created_at": _iso(call.created_at),
        }
        for call in tool_calls[:30]
    ]

    return JSONResponse(
        {
            "generated_at": datetime.now(UTC).isoformat(),
            "has_activity": bool(packs or tool_calls),
            "active_rule_pack": active_out,
            "packs": [
                {
                    "id": str(pack.id),
                    "pack": pack.pack,
                    "version": pack.version,
                    "active": pack.active,
                    "created_by": pack.created_by,
                    "created_at": _iso(pack.created_at),
                    "rule_count": len((pack.document or {}).get("rules", [])),
                }
                for pack in packs
            ],
            "decision_counts": [
                {"decision": decision, "count": counts.get(decision, 0)}
                for decision in ("allow", "deny", "needs_approval", "error")
            ],
            "recent_decisions": recent_decisions,
        }
    )


@router.get("/applications")
async def applications_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        agents = list(
            (
                await session.execute(
                    select(Agent)
                    .where(Agent.project_id == user.project_id)
                    .order_by(Agent.name)
                )
            )
            .scalars()
            .all()
        )
        permissions = list(
            (
                await session.execute(
                    select(AgentPermission).where(
                        AgentPermission.project_id == user.project_id,
                        AgentPermission.superseded_at.is_(None),
                    )
                )
            )
            .scalars()
            .all()
        )
        tool_calls = await _tool_calls(session, user.project_id)
        packs = list(
            (
                await session.execute(
                    select(RulePack)
                    .where(RulePack.project_id == user.project_id)
                    .order_by(RulePack.version.desc())
                )
            )
            .scalars()
            .all()
        )

    permissions_by_agent: dict[Any, list[AgentPermission]] = defaultdict(list)
    for permission in permissions:
        permissions_by_agent[permission.agent_id].append(permission)
    calls_by_agent: dict[Any, list[ToolCall]] = defaultdict(list)
    for call in tool_calls:
        calls_by_agent[call.agent_id].append(call)
    days = _last_days()

    active = next((pack for pack in packs if pack.active), None)
    active_rule_pack = None
    if active is not None:
        document = active.document or {}
        active_rule_pack = {
            "pack": active.pack,
            "version": active.version,
            "rules": [
                {
                    "id": str(rule.get("id", "")),
                    "description": rule.get("description"),
                    "action": rule.get("action"),
                }
                for rule in document.get("rules", [])
            ],
        }

    applications = []
    for agent in agents:
        grants = permissions_by_agent.get(agent.id, [])
        calls = calls_by_agent.get(agent.id, [])
        health = {
            "active": "healthy",
            "quarantined": "degraded",
            "disabled": "down",
        }.get(agent.status, "down")
        per_day_calls: Counter[str] = Counter()
        per_day_denied: Counter[str] = Counter()
        for call in calls:
            day = _day(call.created_at)
            per_day_calls[day] += 1
            if call.decision == "deny":
                per_day_denied[day] += 1
        last = max((_utc(call.created_at) for call in calls), default=None)
        applications.append(
            {
                "id": str(agent.id),
                "name": agent.name,
                "owner": agent.owner,
                "environment": agent.environment,
                "status": agent.status,
                "health": health,
                "created_at": _iso(agent.created_at),
                "last_activity": _iso(last),
                "permissions": [
                    {
                        "tool": grant.tool_name,
                        "action": grant.action,
                        "data_scope": list(grant.data_scope or []),
                        "rate_limit": grant.rate_limit,
                        "value_limit": grant.value_limit,
                    }
                    for grant in grants
                ],
                "recent_decisions": [
                    {
                        "id": str(call.id),
                        "tool_name": call.tool_name,
                        "decision": call.decision,
                        "reason": call.reason,
                        "matched_rule_ids": list(call.matched_rule_ids or []),
                        "created_at": _iso(call.created_at),
                    }
                    for call in calls[:10]
                ],
                "total_calls": len(calls),
                "denied": sum(1 for call in calls if call.decision == "deny"),
                "activity": [
                    {
                        "date": day,
                        "calls": per_day_calls.get(day, 0),
                        "denied": per_day_denied.get(day, 0),
                    }
                    for day in days
                ],
            }
        )

    return JSONResponse(
        {
            "generated_at": datetime.now(UTC).isoformat(),
            "has_activity": bool(agents),
            "active_rule_pack": active_rule_pack,
            "applications": applications,
        }
    )


@router.get("/investigations")
async def investigations_endpoint(
    request: Request,
    user: Annotated[UserContext, Depends(require_role(*VIEW_ROLES))],
    request_id: Annotated[str | None, Query()] = None,
) -> JSONResponse:
    db = request.app.state.db
    async with db.session() as session:
        requests = await _requests(session, user.project_id)
        detections = await _detections(session, user.project_id)
        project = await session.get(Project, user.project_id)
        chosen = None
        if request_id:
            chosen = next((item for item in requests if str(item.id) == request_id), None)
        if chosen is None:
            chosen = next(
                (item for item in requests if any(d.request_id == item.id for d in detections)),
                requests[0] if requests else None,
            )
        messages = (
            await _messages(session, user.project_id, chosen.id) if chosen is not None else []
        )

    if chosen is None:
        return JSONResponse(
            {
                "generated_at": datetime.now(UTC).isoformat(),
                "has_activity": False,
                "investigation": None,
            }
        )

    request_detections = [det for det in detections if det.request_id == chosen.id]
    created = _iso(chosen.created_at) or datetime.now(UTC).isoformat()
    score = round(float(chosen.final_score or 0.0) * 100)
    labels = sorted({_category_label(det.category) for det in request_detections})
    max_score = max((float(det.score) for det in request_detections), default=0.0)
    if chosen.decision == "block":
        severity = "critical" if max_score >= 0.8 else "high"
        status = "contained"
    elif request_detections:
        severity = "medium"
        status = "resolved"
    else:
        severity = "low"
        status = "resolved"

    title = (
        f"{chosen.decision.title()} request with {', '.join(labels)}"
        if labels
        else f"{chosen.decision.title()} model request"
    )
    summary_text = (
        f"Request {str(chosen.id)[:8]} received {created}. Decision: {chosen.decision}, "
        f"risk score {score}/100, inspection {chosen.inspection_status}, "
        f"latency {chosen.latency_ms} ms. "
        + (
            f"Detections: {', '.join(labels)}."
            if labels
            else "No detection signals matched."
        )
    )
    project_name = project.name if project is not None else "project"

    evidence_message = [
        {
            "id": f"ev-msg-{message.id}",
            "label": f"Message {message.position + 1} ({message.role}/{message.channel})",
            "type": "hash",
            "ref": (
                message.content_hash
                + (
                    f" · flags: {', '.join(message.normalization_flags)}"
                    if message.normalization_flags
                    else ""
                )
            ),
        }
        for message in messages
    ]
    detection_evidence = [
        {
            "id": f"ev-det-{det.id}",
            "label": (
                f"{_category_label(det.category)} "
                f"({det.layer}, score {round(float(det.score) * 100)}%)"
            ),
            "type": "log",
            "ref": f"detection:{det.id}",
            "preview": (det.evidence_span or {}).get("signal"),
        }
        for det in request_detections
    ]

    timeline = [
        {
            "id": "tl-request",
            "at": created,
            "stage": "initial-request",
            "title": "Request received",
            "detail": (
                f"Request {chosen.id} inspected with status {chosen.inspection_status}. "
                f"Content hash {chosen.content_hash}."
            ),
            "actor": "system",
            "outcome": "info",
            "evidence": [
                {
                    "id": "ev-request-hash",
                    "label": "Request content hash",
                    "type": "hash",
                    "ref": chosen.content_hash,
                }
            ],
        },
        {
            "id": "tl-normalization",
            "at": created,
            "stage": "normalization",
            "title": "Input normalized",
            "detail": (
                f"{len(messages)} message(s) checked. Detector versions: "
                f"{chosen.detector_versions}."
            ),
            "actor": "system",
            "outcome": "success",
            "evidence": evidence_message,
        },
        {
            "id": "tl-detection",
            "at": created,
            "stage": "threat-detection",
            "title": (
                "Threat signals detected" if request_detections else "No threat signals detected"
            ),
            "detail": (
                f"{len(request_detections)} detection(s): "
                + ", ".join(
                    f"{_category_label(det.category)} ({round(float(det.score) * 100)}%)"
                    for det in request_detections
                )
                if request_detections
                else "Heuristic detectors returned no matches."
            ),
            "actor": "policy",
            "outcome": (
                "blocked"
                if chosen.decision == "block"
                else ("info" if request_detections else "success")
            ),
            "evidence": detection_evidence,
        },
        {
            "id": "tl-policy",
            "at": created,
            "stage": "policy-decision",
            "title": f"Policy decision: {chosen.decision}",
            "detail": (
                f"Final risk score {score}/100. Policy version {chosen.policy_version}. "
                f"Inspection status {chosen.inspection_status}."
            ),
            "actor": "policy",
            "outcome": "blocked" if chosen.decision == "block" else "success",
            "evidence": [
                {
                    "id": "ev-policy",
                    "label": "Policy version",
                    "type": "hash",
                    "ref": (
                        f"v{chosen.policy_version}"
                        if chosen.policy_version is not None
                        else "unset"
                    ),
                }
            ],
        },
        {
            "id": "tl-execution",
            "at": created,
            "stage": "execution",
            "title": (
                "Request refused before upstream"
                if chosen.decision == "block"
                else "Request forwarded upstream"
            ),
            "detail": (
                f"Decision {chosen.decision} in {chosen.latency_ms} ms. "
                + (
                    "The model call was not made."
                    if chosen.decision == "block"
                    else "Sanitized or allowed content was sent to the model provider."
                    if chosen.decision == "sanitize"
                    else "Content was sent to the model provider unchanged."
                )
            ),
            "actor": "system",
            "outcome": "blocked" if chosen.decision == "block" else "success",
            "evidence": [
                {
                    "id": "ev-audit",
                    "label": "Audit content hash",
                    "type": "hash",
                    "ref": chosen.row_hash or chosen.content_hash,
                }
            ],
        },
        {
            "id": "tl-evidence",
            "at": created,
            "stage": "evidence",
            "title": "Audit record sealed",
            "detail": (
                f"Request row stored with content hash {chosen.content_hash}. "
                + (
                    "Sanitized payload is stored."
                    if chosen.redacted_text
                    else "Raw content is not stored."
                )
            ),
            "actor": "system",
            "outcome": "success",
            "evidence": [
                {
                    "id": "ev-content-hash",
                    "label": "Content hash",
                    "type": "hash",
                    "ref": chosen.content_hash,
                }
            ],
        },
    ]

    return JSONResponse(
        {
            "generated_at": datetime.now(UTC).isoformat(),
            "has_activity": True,
            "investigation": {
                "summary": {
                    "id": f"req_{str(chosen.id)[:8]}",
                    "title": title,
                    "severity": severity,
                    "status": status,
                    "application": project_name,
                    "agent": "not linked to a request",
                    "requestId": str(chosen.id),
                    "createdAt": created,
                    "assignedTo": "unassigned",
                    "tags": [
                        *[label.lower().replace(" ", "-") for label in labels],
                        chosen.decision,
                    ],
                    "summary": summary_text,
                },
                "timeline": timeline,
            },
        }
    )
