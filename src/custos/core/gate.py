"""The action gate: decide one proposed tool call and record it.

The gate runs in this order:

1. Load the agent's active grants.
2. Compute effective authority (agent, grant, requester scope, task scope).
3. Ask the rule engine. A local stub allows when `core.rules` is absent.
4. Write the tool call row and the decision in one transaction.

The decision and the record are written together. When the record cannot be
written, the gate fails closed and raises `GateRecordingError`.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from custos.core.authority import (
    AuthorityInput,
    Grant,
    evaluate_authority,
)
from custos.storage.models import ToolCall
from custos.storage.repositories import (
    get_agent,
    list_agent_permissions,
    upsert_requester_profile,
)
from custos.telemetry.logging import get_logger

DECISION_ALLOW = "allow"
DECISION_DENY = "deny"
DECISION_NEEDS_APPROVAL = "needs_approval"

RULE_ALLOW = "allow"
RULE_DENY = "deny"
RULE_DENY_ALWAYS = "deny_always"
RULE_REQUIRE_APPROVAL = "require_approval"

logger = get_logger("custos.gate")


class GateRecordingError(RuntimeError):
    """The decision could not be recorded. The gate fails closed."""


@dataclass(frozen=True)
class CallContext:
    untrusted_content: bool = False
    request_id: str | None = None
    data_scope: tuple[str, ...] = ()


@dataclass(frozen=True)
class GateCall:
    tool: str
    arguments: dict[str, Any]
    requester_external_id: str
    operator_role: str
    asserted_by: str
    task_id: str
    task_scope: tuple[str, ...]
    context: CallContext = field(default_factory=CallContext)


@dataclass(frozen=True)
class GateOutcome:
    decision: str
    reason: str
    tool_call_id: uuid.UUID
    matched_rule_ids: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class RuleEvaluation:
    outcome: str
    reason: str
    matched_rule_ids: tuple[str, ...] = ()


def canonical_json(value: Any) -> str:
    """Canonical JSON for hashing: sorted keys, no insignificant whitespace."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def hash_arguments(arguments: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(arguments).encode("utf-8")).hexdigest()


def _chain_hash(previous: str | None, payload: dict[str, Any]) -> str:
    body = canonical_json({"prev_hash": previous, **payload})
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def _stub_rule_evaluation() -> RuleEvaluation:
    """Allow. Backend B replaces this stub with its rule engine."""
    return RuleEvaluation(outcome=RULE_ALLOW, reason="No rule matched.")


def _coerce_rule_evaluation(result: Any) -> RuleEvaluation:
    """Read the result of `core.rules.evaluate` in either object or mapping form."""
    if isinstance(result, dict):
        outcome = str(result.get("outcome", RULE_ALLOW))
        reason = str(result.get("reason") or result.get("message") or "Rule matched.")
        matched = tuple(str(item) for item in result.get("matched_rule_ids") or ())
    else:
        outcome = str(getattr(result, "outcome", RULE_ALLOW))
        reason = str(getattr(result, "reason", None) or getattr(result, "message", "") or "")
        matched = tuple(str(item) for item in getattr(result, "matched_rule_ids", ()) or ())
    if outcome not in {RULE_ALLOW, RULE_DENY, RULE_DENY_ALWAYS, RULE_REQUIRE_APPROVAL}:
        raise ValueError(f"unknown rule outcome {outcome!r}")
    return RuleEvaluation(
        outcome=outcome, reason=reason or "Rule matched.", matched_rule_ids=matched
    )


def evaluate_rules(payload: dict[str, Any]) -> RuleEvaluation:
    """Call the rule engine when it exists, otherwise the local stub.

    Backend B owns `core/rules.py`. This function is the only place the gate reaches
    it, so replacing the stub needs no other change.
    """
    try:
        rule_engine = importlib.import_module("custos.core.rules")
    except ModuleNotFoundError as exc:
        if exc.name != "custos.core.rules":
            raise
        return _stub_rule_evaluation()
    return _coerce_rule_evaluation(rule_engine.evaluate(payload))


def _rule_payload(call: GateCall, *, agent_id: uuid.UUID, agent_name: str) -> dict[str, Any]:
    return {
        "tool": call.tool,
        "agent": agent_name,
        "agent_id": str(agent_id),
        "arguments": call.arguments,
        "requester_role": call.operator_role,
        "requester_external_id": call.requester_external_id,
        "task_id": call.task_id,
        "task_scope": list(call.task_scope),
        "context": {
            "untrusted_content": call.context.untrusted_content,
            "request_id": call.context.request_id,
            "data_scope": list(call.context.data_scope),
        },
    }


def _decision_for_rule(evaluation: RuleEvaluation) -> str:
    if evaluation.outcome in {RULE_DENY, RULE_DENY_ALWAYS}:
        return DECISION_DENY
    if evaluation.outcome == RULE_REQUIRE_APPROVAL:
        return DECISION_NEEDS_APPROVAL
    return DECISION_ALLOW


async def _record_tool_call(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    agent_id: uuid.UUID,
    requester_id: uuid.UUID | None,
    call: GateCall,
    arguments_hash: str,
    decision: str,
    reason: str,
    matched_rule_ids: list[str],
) -> uuid.UUID:
    tool_call_id = uuid.uuid4()
    previous = await session.execute(
        select(ToolCall.row_hash)
        .where(ToolCall.project_id == project_id)
        .order_by(ToolCall.created_at.desc())
        .limit(1)
    )
    prev_hash = previous.scalar_one_or_none()
    row_hash = _chain_hash(
        prev_hash,
        {
            "id": str(tool_call_id),
            "project_id": str(project_id),
            "agent_id": str(agent_id),
            "task_id": call.task_id,
            "tool_name": call.tool,
            "arguments_hash": arguments_hash,
            "decision": decision,
            "reason": reason,
            "matched_rule_ids": matched_rule_ids,
        },
    )
    session.add(
        ToolCall(
            id=tool_call_id,
            project_id=project_id,
            agent_id=agent_id,
            requester_id=requester_id,
            task_id=call.task_id,
            task_scope=list(call.task_scope),
            tool_name=call.tool,
            arguments_hash=arguments_hash,
            arguments_json=call.arguments,
            decision=decision,
            reason=reason,
            matched_rule_ids=matched_rule_ids,
            prev_hash=prev_hash,
            row_hash=row_hash,
        )
    )
    await session.commit()
    return tool_call_id


async def check_action(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    agent_id: uuid.UUID,
    call: GateCall,
) -> GateOutcome:
    """Decide one call and record it. The agent must already be authenticated."""
    agent = await get_agent(session, project_id=project_id, agent_id=agent_id)
    if agent is None:
        raise GateRecordingError("agent row disappeared during the check")

    permissions = await list_agent_permissions(session, project_id=project_id, agent_id=agent_id)
    requester = await upsert_requester_profile(
        session,
        project_id=project_id,
        external_id=call.requester_external_id,
        operator_role=call.operator_role,
    )

    authority = evaluate_authority(
        AuthorityInput(
            tool=call.tool,
            agent_status=agent.status,
            grants=tuple(
                Grant(
                    tool_name=item.tool_name,
                    action=item.action,
                    data_scope=tuple(item.data_scope or ()),
                    rate_limit=item.rate_limit,
                    value_limit=item.value_limit,
                )
                for item in permissions
            ),
            operator_role=call.operator_role,
            requester_scopes=tuple(requester.scopes or ()),
            task_scope=call.task_scope,
            asserted_data_scope=call.context.data_scope,
        )
    )

    arguments_hash = hash_arguments(call.arguments)
    if not authority.allowed:
        decision = DECISION_DENY
        reason = authority.reason
        matched_rule_ids: list[str] = []
    else:
        try:
            evaluation = evaluate_rules(
                _rule_payload(call, agent_id=agent.id, agent_name=agent.name)
            )
        except Exception as exc:
            # A broken rule engine must not allow a call.
            logger.error(
                "rule_evaluation_failed",
                error_type=type(exc).__name__,
                project_id=str(project_id),
                tool=call.tool,
            )
            raise GateRecordingError("rule evaluation failed") from exc
        decision = _decision_for_rule(evaluation)
        reason = evaluation.reason if decision != DECISION_ALLOW else authority.reason
        matched_rule_ids = list(evaluation.matched_rule_ids)

    try:
        tool_call_id = await _record_tool_call(
            session,
            project_id=project_id,
            agent_id=agent.id,
            requester_id=requester.id,
            call=call,
            arguments_hash=arguments_hash,
            decision=decision,
            reason=reason,
            matched_rule_ids=matched_rule_ids,
        )
    except SQLAlchemyError as exc:
        await session.rollback()
        logger.error(
            "tool_call_commit_failed",
            severity="emergency",
            error_type=type(exc).__name__,
            project_id=str(project_id),
            tool=call.tool,
        )
        raise GateRecordingError("audit commit failed; fail_mode is closed") from exc

    logger.info(
        "gate_decision",
        decision=decision,
        reason_code=authority.reason_code,
        tool=call.tool,
        tool_call_id=str(tool_call_id),
        project_id=str(project_id),
        agent_id=str(agent.id),
    )
    return GateOutcome(
        decision=decision,
        reason=reason,
        tool_call_id=tool_call_id,
        matched_rule_ids=matched_rule_ids,
    )


__all__ = [
    "CallContext",
    "GateCall",
    "GateOutcome",
    "GateRecordingError",
    "canonical_json",
    "check_action",
    "evaluate_rules",
    "hash_arguments",
]
