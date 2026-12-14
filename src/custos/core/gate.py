"""The action gate: decide one proposed tool call and record it.

The gate runs in this order:

1. Load the agent's active grants.
2. Compute effective authority (agent, grant, requester scope, task scope).
3. Ask the rule engine. A local stub allows when `core.rules` is absent.
4. Write the tool call row, the decision and the idempotency record in one
   transaction.

The decision and the record are written together. When the record cannot be
written, the gate fails closed and raises `GateRecordingError`.

Every call carries an `Idempotency-Key`. A repeat of the same request returns the
first decision and adds no new tool call. A changed request under the same key
raises `IdempotencyConflict` and is refused.

Step 3 of the enforcement order checks the tool definition hash. The gate calls
`core.tool_integrity.verify` when Backend B ships it and otherwise uses a local stub
that blocks a definition whose current hash differs from its pinned hash.

An allowed call gets a signed single-use authorization. The token and its nonce are
written with the tool call, so a retry returns the same token and a connector can
consume it once.

A call that a rule holds gets a pending approval, written in the same transaction and
bound to the argument hash of the call. The response carries `approval_request`.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from custos.core.approvals import APPROVAL_TTL, approval_out, create_request
from custos.core.authority import (
    AuthorityInput,
    Grant,
    evaluate_authority,
)
from custos.core.authorizations import issue_authorization
from custos.core.untrusted_context import UNTRUSTED_CONTENT_REASON, requires_approval
from custos.storage.models import ToolAuthorization, ToolCall, ToolDefinition
from custos.storage.repositories import (
    find_idempotency_key,
    get_active_rule_pack,
    get_agent,
    get_project,
    list_agent_permissions,
    list_tool_definitions,
    save_idempotency_key,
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

GATE_ENDPOINT = "/v1/gate/check"
IDEMPOTENCY_TTL = timedelta(hours=24)

logger = get_logger("custos.gate")


class GateRecordingError(RuntimeError):
    """The decision could not be recorded. The gate fails closed."""


class IdempotencyConflict(RuntimeError):
    """The same idempotency key was used for a different request."""


@dataclass(frozen=True)
class CallContext:
    untrusted_content: bool = False
    request_id: str | None = None
    data_scope: tuple[str, ...] = ()
    source_server: str | None = None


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
    authorization: dict[str, Any] | None = None
    approval_request: dict[str, Any] | None = None
    replayed: bool = False

    def to_response(self) -> dict[str, Any]:
        """The wire body. A repeat of the same idempotency key rebuilds it exactly."""
        return {
            "decision": self.decision,
            "reason": self.reason,
            "tool_call_id": str(self.tool_call_id),
            "matched_rule_ids": self.matched_rule_ids,
            "authorization": self.authorization,
            "approval_request": self.approval_request,
        }


@dataclass(frozen=True)
class RuleEvaluation:
    outcome: str
    reason: str
    matched_rule_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class IntegrityResult:
    allowed: bool
    reason: str
    definition_id: uuid.UUID | None = None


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


def definition_hash(definition: dict[str, Any]) -> str:
    """SHA-256 of the canonical definition. The pinned hash uses the same rule."""
    return hashlib.sha256(canonical_json(definition).encode("utf-8")).hexdigest()


def _definition_matches(tool: str, definition: ToolDefinition) -> bool:
    """A gate tool name is `server.tool`; a definition row may hold either form."""
    return definition.name == tool or tool.endswith(f".{definition.name}")


def _stub_tool_integrity(
    tool: str, definitions: list[ToolDefinition], *, require_registered: bool = False
) -> IntegrityResult:
    """Compare the current definition with its pinned hash.

    `core.tool_integrity.verify` replaces this stub. An unregistered tool passes
    unless the project requires every tool to be registered.
    """
    candidates = [item for item in definitions if _definition_matches(tool, item)]
    if not candidates and require_registered:
        return IntegrityResult(
            allowed=False,
            reason=f"The tool {tool} is not registered in this project.",
        )
    for definition in candidates:
        if definition.status == "blocked":
            return IntegrityResult(
                allowed=False,
                reason=f"The definition of {tool} is blocked.",
                definition_id=definition.id,
            )
        if definition_hash(definition.definition_json) != definition.pinned_hash:
            return IntegrityResult(
                allowed=False,
                reason=f"The definition of {tool} changed since it was approved.",
                definition_id=definition.id,
            )
    return IntegrityResult(allowed=True, reason="The definition matches its pinned hash.")


def evaluate_tool_integrity(
    tool: str,
    definitions: list[ToolDefinition],
    *,
    require_registered: bool = False,
) -> IntegrityResult:
    """Call B's tool integrity module when it exists, otherwise the local stub."""
    try:
        integrity = importlib.import_module("custos.core.tool_integrity")
    except ModuleNotFoundError as exc:
        if exc.name != "custos.core.tool_integrity":
            raise
        return _stub_tool_integrity(tool, definitions, require_registered=require_registered)
    result = integrity.verify(
        {
            "tool": tool,
            "require_registered": require_registered,
            "definitions": [
                {
                    "id": str(item.id),
                    "name": item.name,
                    "status": item.status,
                    "pinned_hash": item.pinned_hash,
                    "definition_json": item.definition_json,
                }
                for item in definitions
            ],
        }
    )
    if isinstance(result, dict):
        allowed = bool(result.get("allowed", False))
        reason = str(result.get("reason") or "Tool integrity check failed.")
        raw_id = result.get("definition_id")
    else:
        allowed = bool(getattr(result, "allowed", False))
        reason = str(getattr(result, "reason", None) or "Tool integrity check failed.")
        raw_id = getattr(result, "definition_id", None)
    return IntegrityResult(
        allowed=allowed,
        reason=reason,
        definition_id=uuid.UUID(str(raw_id)) if raw_id else None,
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


def _rule_payload(
    call: GateCall,
    *,
    agent_id: uuid.UUID,
    agent_name: str,
    project_id: uuid.UUID,
    rules: list[Any] | None,
) -> dict[str, Any]:
    return {
        "project_id": str(project_id),
        "rules": rules,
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
            "source_server": call.context.source_server,
        },
    }


def _decision_for_rule(evaluation: RuleEvaluation) -> str:
    if evaluation.outcome in {RULE_DENY, RULE_DENY_ALWAYS}:
        return DECISION_DENY
    if evaluation.outcome == RULE_REQUIRE_APPROVAL:
        return DECISION_NEEDS_APPROVAL
    return DECISION_ALLOW


def _request_hash(call: GateCall) -> str:
    """Hash of the whole request. Two calls with the same key must match it."""
    return hashlib.sha256(
        canonical_json(
            {
                "tool": call.tool,
                "arguments": call.arguments,
                "requester_external_id": call.requester_external_id,
                "operator_role": call.operator_role,
                "asserted_by": call.asserted_by,
                "task_id": call.task_id,
                "task_scope": list(call.task_scope),
                "context": {
                    "untrusted_content": call.context.untrusted_content,
                    "request_id": call.context.request_id,
                    "data_scope": list(call.context.data_scope),
                    "source_server": call.context.source_server,
                },
            }
        ).encode("utf-8")
    ).hexdigest()


def _is_expired(expires_at: datetime) -> bool:
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at <= datetime.now(UTC)


def _outcome_from_record(response: dict[str, Any]) -> GateOutcome:
    return GateOutcome(
        decision=str(response["decision"]),
        reason=str(response["reason"]),
        tool_call_id=uuid.UUID(str(response["tool_call_id"])),
        matched_rule_ids=[str(item) for item in response.get("matched_rule_ids") or ()],
        authorization=response.get("authorization"),
        approval_request=response.get("approval_request"),
        replayed=True,
    )


async def _replay(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    idempotency_key: str,
    request_hash: str,
) -> GateOutcome | None:
    """Return the first decision for this key, or None when the key is new."""
    record = await find_idempotency_key(
        session, project_id=project_id, endpoint=GATE_ENDPOINT, key=idempotency_key
    )
    if record is None:
        return None
    if _is_expired(record.expires_at):
        # The window closed: forget the old result and decide again.
        await session.delete(record)
        await session.flush()
        return None
    if record.request_hash != request_hash:
        raise IdempotencyConflict("idempotency key reused for a different request")
    return _outcome_from_record(record.response_json)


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
    idempotency_key: str,
    request_hash: str,
    authorization_secret: bytes,
) -> tuple[uuid.UUID, dict[str, Any] | None, dict[str, Any] | None]:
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
    authorization: dict[str, Any] | None = None
    if decision == DECISION_ALLOW:
        issued = issue_authorization(
            secret=authorization_secret,
            project_id=project_id,
            agent_id=agent_id,
            tool_call_id=tool_call_id,
            tool=call.tool,
            arguments_hash=arguments_hash,
        )
        session.add(
            ToolAuthorization(
                project_id=project_id,
                tool_call_id=tool_call_id,
                agent_id=agent_id,
                arguments_hash=arguments_hash,
                nonce=issued.nonce,
                kind=issued.kind,
                key_id="k1",
                issued_at=issued.issued_at,
                expires_at=issued.expires_at,
                status="issued",
            )
        )
        authorization = issued.to_response()
    approval_request: dict[str, Any] | None = None
    if decision == DECISION_NEEDS_APPROVAL:
        approval = await create_request(
            session,
            project_id=project_id,
            tool_call_id=tool_call_id,
            args_hash=arguments_hash,
            ttl=APPROVAL_TTL,
        )
        approval_request = approval_out(approval)
    await save_idempotency_key(
        session,
        project_id=project_id,
        endpoint=GATE_ENDPOINT,
        key=idempotency_key,
        request_hash=request_hash,
        status_code=200,
        response={
            "decision": decision,
            "reason": reason,
            "tool_call_id": str(tool_call_id),
            "matched_rule_ids": matched_rule_ids,
            "authorization": authorization,
            "approval_request": approval_request,
        },
        expires_at=datetime.now(UTC) + IDEMPOTENCY_TTL,
    )
    await session.commit()
    return tool_call_id, authorization, approval_request


async def check_action(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    agent_id: uuid.UUID,
    call: GateCall,
    idempotency_key: str,
    authorization_secret: bytes,
) -> GateOutcome:
    """Decide one call and record it. The agent must already be authenticated."""
    request_hash = _request_hash(call)
    replay = await _replay(
        session,
        project_id=project_id,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
    )
    if replay is not None:
        logger.info(
            "gate_replayed",
            decision=replay.decision,
            tool=call.tool,
            tool_call_id=str(replay.tool_call_id),
            project_id=str(project_id),
            agent_id=str(agent_id),
        )
        return replay

    agent = await get_agent(session, project_id=project_id, agent_id=agent_id)
    if agent is None:
        raise GateRecordingError("agent row disappeared during the check")
    project = await get_project(session, project_id=project_id)
    if project is None:
        raise GateRecordingError("project row disappeared during the check")

    permissions = await list_agent_permissions(session, project_id=project_id, agent_id=agent_id)
    definitions = await list_tool_definitions(session, project_id=project_id)
    active_pack = await get_active_rule_pack(session, project_id=project_id)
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

    integrity = evaluate_tool_integrity(
        call.tool,
        definitions,
        require_registered=project.require_registered_tools,
    )
    if not integrity.allowed and integrity.definition_id is not None:
        # A changed definition is quarantined with the decision, in the same commit.
        for definition in definitions:
            if definition.id == integrity.definition_id:
                definition.status = "blocked"

    arguments_hash = hash_arguments(call.arguments)
    if not integrity.allowed:
        decision = DECISION_DENY
        reason = integrity.reason
        matched_rule_ids: list[str] = []
    elif not authority.allowed:
        decision = DECISION_DENY
        reason = authority.reason
        matched_rule_ids = []
    else:
        try:
            evaluation = evaluate_rules(
                _rule_payload(
                    call,
                    agent_id=agent.id,
                    agent_name=agent.name,
                    project_id=project_id,
                    rules=(
                        list(active_pack.document.get("rules") or [])
                        if active_pack is not None
                        else None
                    ),
                )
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
        if decision == DECISION_ALLOW and requires_approval(
            call.context.untrusted_content,
            call.tool,
            ((item.tool_name, item.action) for item in permissions),
        ):
            decision = DECISION_NEEDS_APPROVAL
            reason = UNTRUSTED_CONTENT_REASON

    try:
        tool_call_id, authorization, approval_request = await _record_tool_call(
            session,
            project_id=project_id,
            agent_id=agent.id,
            requester_id=requester.id,
            call=call,
            arguments_hash=arguments_hash,
            decision=decision,
            reason=reason,
            matched_rule_ids=matched_rule_ids,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            authorization_secret=authorization_secret,
        )
    except IntegrityError as exc:
        # Another request with this key committed first. Serve its record.
        await session.rollback()
        replay = await _replay(
            session,
            project_id=project_id,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
        )
        if replay is not None:
            return replay
        logger.error(
            "tool_call_commit_failed",
            severity="emergency",
            error_type=type(exc).__name__,
            project_id=str(project_id),
            tool=call.tool,
        )
        raise GateRecordingError("audit commit failed; fail_mode is closed") from exc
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
        authorization=authorization,
        approval_request=approval_request,
    )


__all__ = [
    "CallContext",
    "GateCall",
    "GateOutcome",
    "GateRecordingError",
    "IdempotencyConflict",
    "IntegrityResult",
    "canonical_json",
    "check_action",
    "definition_hash",
    "evaluate_rules",
    "evaluate_tool_integrity",
    "hash_arguments",
]
