"""Effective authority for one proposed tool call.

Effective authority is the intersection of what the agent was granted, what the
requester's operator role allows and what the current task covers. A call is allowed
only when it is inside all three. An unknown factor never widens a grant.

This module is pure: it takes plain values and returns a result. The gate
(`core.gate`) loads those values from the database and records the result.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

AGENT_ACTIVE = "active"

# Reason codes. They are stable values for the dashboard and for tests.
REASON_WITHIN_AUTHORITY = "within_authority"
REASON_AGENT_NOT_ACTIVE = "agent_not_active"
REASON_TOOL_NOT_GRANTED = "tool_not_granted"
REASON_SCOPE_OUTSIDE_GRANT = "data_scope_outside_grant"
REASON_SCOPE_OUTSIDE_REQUESTER = "data_scope_outside_requester"
REASON_SCOPE_OUTSIDE_TASK = "data_scope_outside_task"


@dataclass(frozen=True)
class Grant:
    """One active agent permission row, in plain form."""

    tool_name: str
    action: str
    data_scope: tuple[str, ...] = ()
    rate_limit: dict[str, Any] | None = None
    value_limit: dict[str, Any] | None = None


@dataclass(frozen=True)
class AuthorityInput:
    """Everything the intersection needs, already loaded."""

    tool: str
    agent_status: str
    grants: tuple[Grant, ...]
    operator_role: str
    requester_scopes: tuple[str, ...] = ()
    task_scope: tuple[str, ...] = ()
    asserted_data_scope: tuple[str, ...] = ()


@dataclass(frozen=True)
class AuthorityResult:
    allowed: bool
    reason_code: str
    reason: str
    grant: Grant | None = None
    effective_scope: tuple[str, ...] = field(default_factory=tuple)


def _labels(values: tuple[str, ...]) -> set[str]:
    return {value.strip() for value in values if value and value.strip()}


def _matching_grant(grants: tuple[Grant, ...], tool: str) -> Grant | None:
    """Pick the grant for this tool.

    The gate request has no separate action field yet, so the grant itself supplies
    the action. When several grants exist for one tool, the widest scope wins and the
    order is deterministic.
    """
    candidates = [grant for grant in grants if grant.tool_name == tool]
    if not candidates:
        return None
    return sorted(candidates, key=lambda grant: (-len(grant.data_scope), grant.action))[0]


def _deny(code: str, reason: str, grant: Grant | None = None) -> AuthorityResult:
    return AuthorityResult(allowed=False, reason_code=code, reason=reason, grant=grant)


def evaluate_authority(request: AuthorityInput) -> AuthorityResult:
    """Check the agent, grant, requester and task factors, in that order."""
    # 1. The agent must be registered and active.
    if request.agent_status != AGENT_ACTIVE:
        return _deny(
            REASON_AGENT_NOT_ACTIVE,
            f"Agent status is '{request.agent_status}', not active.",
        )

    # 4. The call must be inside the agent's grants. Default deny.
    grant = _matching_grant(request.grants, request.tool)
    if grant is None:
        return _deny(
            REASON_TOOL_NOT_GRANTED,
            f"Agent has no grant for tool '{request.tool}'.",
        )

    granted_scope = _labels(grant.data_scope)
    asserted = _labels(request.asserted_data_scope)
    requester = _labels(request.requester_scopes)
    task = _labels(request.task_scope)

    # A caller cannot assert a scope label that the grant does not hold.
    if asserted and not asserted <= granted_scope:
        return _deny(
            REASON_SCOPE_OUTSIDE_GRANT,
            "Requested data scope is outside the agent grant for this tool.",
            grant,
        )

    effective = granted_scope & asserted if asserted else set(granted_scope)

    # 5. The requester's operator scope may narrow the grant, never widen it.
    if requester and granted_scope and not granted_scope & requester:
        return _deny(
            REASON_SCOPE_OUTSIDE_REQUESTER,
            f"Operator role '{request.operator_role}' has no scope for tool '{grant.tool_name}'.",
            grant,
        )
    if requester:
        effective &= requester

    # 6. The task scope may narrow the grant, never widen it.
    if task and granted_scope and not granted_scope & task:
        return _deny(
            REASON_SCOPE_OUTSIDE_TASK,
            f"Task scope does not cover tool '{grant.tool_name}'.",
            grant,
        )
    if task:
        effective &= task

    return AuthorityResult(
        allowed=True,
        reason_code=REASON_WITHIN_AUTHORITY,
        reason=(
            f"Call is inside the agent grant (action '{grant.action}'), "
            "the requester scope and the task scope."
        ),
        grant=grant,
        effective_scope=tuple(sorted(effective)),
    )
