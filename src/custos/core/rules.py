"""Business rules: validation, precedence and evaluation.

This is the Backend B rule engine. A rule is YAML data, checked against the grammar
in `docs/rules-spec.md` before any version can become active.

`evaluate(payload)` is pure. The gate loads the active pack and passes its rules in
the payload under `rules`, so this module never reaches the database. When no rules
are supplied the result is `allow` with no matched rule, which is the old stub
behaviour.

Limits are in memory and reset on restart. They are counters, not a quota service.
"""

from __future__ import annotations

import re
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Final, NoReturn, cast

import yaml

OUTCOME_ALLOW: Final = "allow"
OUTCOME_DENY: Final = "deny"
OUTCOME_DENY_ALWAYS: Final = "deny_always"
OUTCOME_REQUIRE_APPROVAL: Final = "require_approval"

ACTIONS: Final = frozenset(
    {OUTCOME_ALLOW, OUTCOME_DENY, OUTCOME_DENY_ALWAYS, OUTCOME_REQUIRE_APPROVAL}
)
SEVERITIES: Final = ("low", "medium", "high", "critical")
SEVERITY_RANK: Final = {name: rank for rank, name in enumerate(SEVERITIES)}

CONDITION_FIELDS: Final = frozenset(
    {
        "tool",
        "agent",
        "args",
        "requester_role",
        "task_scope",
        "time_window",
        "context",
        "rate",
        "value",
        "forbid_flow",
    }
)
RULE_FIELDS: Final = frozenset(
    {"id", "description", "when", "action", "severity", "approver_role", "message"}
)
PACK_FIELDS: Final = frozenset({"pack", "version", "description", "metadata", "tools", "rules"})
OPERATORS: Final = frozenset(
    {"eq", "neq", "gt", "gte", "lt", "lte", "in", "not_in", "matches", "contains", "exists"}
)
APPROVER_ROLES: Final = ("approver",)

_WINDOW_RE: Final = re.compile(r"^([01][0-9]|2[0-3]):([0-5][0-9])$")
_SECONDS_PER_DAY: Final = 24 * 60 * 60


class RuleValidationError(ValueError):
    """A pack or rule did not match the grammar. The pack must not activate."""

    def __init__(
        self, code: str, message: str, *, rule_id: str | None = None, field: str = ""
    ) -> None:
        super().__init__(message)
        self.code = code
        self.rule_id = rule_id
        self.field = field


@dataclass(frozen=True)
class RuleEvaluation:
    outcome: str
    reason: str
    matched_rule_ids: tuple[str, ...] = ()
    severity: str = "low"


@dataclass
class _Counter:
    calls: deque[float] = field(default_factory=deque)
    values: deque[tuple[float, float]] = field(default_factory=deque)


_COUNTERS: dict[tuple[str, str], _Counter] = {}
_CLOCK: Callable[[], float] = time.monotonic


def reset_counters() -> None:
    """Clear every rate and value counter. Tests and the demo use this."""
    _COUNTERS.clear()


def _now(payload: dict[str, Any]) -> datetime:
    raw = payload.get("now")
    if isinstance(raw, datetime):
        return raw if raw.tzinfo else raw.replace(tzinfo=UTC)
    return datetime.now(UTC)


def _monotonic(payload: dict[str, Any]) -> float:
    raw = payload.get("monotonic")
    if isinstance(raw, int | float):
        return float(raw)
    return _CLOCK()


# --------------------------------------------------------------------------- schema


def _fail(code: str, message: str, *, rule_id: str | None = None, field: str = "") -> NoReturn:
    raise RuleValidationError(code, message, rule_id=rule_id, field=field)


def _str_list(value: Any, *, rule_id: str, field_name: str) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return list(value)
    _fail(
        "type_mismatch",
        f"{field_name} must be a string or a list of strings",
        rule_id=rule_id,
        field=field_name,
    )


def _check_operator(value: Any, *, rule_id: str, field_name: str) -> None:
    if isinstance(value, dict):
        if len(value) != 1:
            _fail(
                "invalid_operator",
                f"{field_name} must have exactly one operator",
                rule_id=rule_id,
                field=field_name,
            )
        operator = next(iter(value))
        if operator not in OPERATORS:
            _fail(
                "invalid_operator",
                f"unknown operator {operator!r}",
                rule_id=rule_id,
                field=field_name,
            )
        operand = value[operator]
        if operator == "exists" and not isinstance(operand, bool):
            _fail(
                "type_mismatch",
                "exists takes true or false",
                rule_id=rule_id,
                field=field_name,
            )
        if operator == "matches":
            if not isinstance(operand, str):
                _fail("type_mismatch", "matches takes a string", rule_id=rule_id, field=field_name)
            if len(operand) > 200:
                _fail("invalid_operator", "regex is too long", rule_id=rule_id, field=field_name)
            try:
                re.compile(operand)
            except re.error as exc:
                _fail(
                    "invalid_operator",
                    f"regex does not compile: {exc}",
                    rule_id=rule_id,
                    field=field_name,
                )
        if operator in {"in", "not_in"} and not isinstance(operand, list):
            _fail(
                "type_mismatch",
                f"{operator} takes a list",
                rule_id=rule_id,
                field=field_name,
            )
        return
    if isinstance(value, list):
        _fail(
            "invalid_operator",
            f"{field_name} must hold exactly one operator, not a list",
            rule_id=rule_id,
            field=field_name,
        )


def _validate_when(when: Any, *, rule_id: str) -> dict[str, Any]:
    if not isinstance(when, dict):
        _fail("type_mismatch", "when must be a mapping", rule_id=rule_id, field="when")
    if not when:
        _fail("empty_when", "when has no condition", rule_id=rule_id, field="when")
    unknown = set(when) - CONDITION_FIELDS
    if unknown:
        _fail(
            "unknown_field",
            f"unknown condition field {sorted(unknown)[0]!r}",
            rule_id=rule_id,
            field="when",
        )

    if "tool" in when:
        _str_list(when["tool"], rule_id=rule_id, field_name="when.tool")
    if "requester_role" in when:
        _str_list(when["requester_role"], rule_id=rule_id, field_name="when.requester_role")
    if "task_scope" in when:
        _str_list(when["task_scope"], rule_id=rule_id, field_name="when.task_scope")
    if "agent" in when:
        agent = when["agent"]
        if isinstance(agent, dict):
            _check_operator(agent, rule_id=rule_id, field_name="when.agent")
        else:
            _str_list(agent, rule_id=rule_id, field_name="when.agent")
    if "args" in when:
        args = when["args"]
        if not isinstance(args, dict) or not args:
            _fail(
                "type_mismatch",
                "args must be a non-empty mapping",
                rule_id=rule_id,
                field="when.args",
            )
        for name, constraint in args.items():
            _check_operator(constraint, rule_id=rule_id, field_name=f"when.args.{name}")
    if "context" in when:
        context = when["context"]
        if not isinstance(context, dict) or not context:
            _fail(
                "type_mismatch",
                "context must be a non-empty mapping",
                rule_id=rule_id,
                field="when.context",
            )
    if "time_window" in when:
        window = when["time_window"]
        if not isinstance(window, dict):
            _fail(
                "type_mismatch",
                "time_window must be a mapping",
                rule_id=rule_id,
                field="when.time_window",
            )
        unknown_window = set(window) - {"days", "start", "end"}
        if unknown_window:
            _fail(
                "unknown_field",
                f"unknown time_window field {sorted(unknown_window)[0]!r}",
                rule_id=rule_id,
                field="when.time_window",
            )
        days = window.get("days")
        if days is not None:
            if not isinstance(days, list) or not all(isinstance(day, str) for day in days):
                _fail(
                    "type_mismatch",
                    "days must be a list of names",
                    rule_id=rule_id,
                    field="when.time_window.days",
                )
            valid_days = {"mon", "tue", "wed", "thu", "fri", "sat", "sun"}
            if not set(days) <= valid_days:
                _fail(
                    "invalid_window",
                    "days must be mon to sun",
                    rule_id=rule_id,
                    field="when.time_window.days",
                )
        for key in ("start", "end"):
            if key in window and not (
                isinstance(window[key], str) and _WINDOW_RE.match(window[key])
            ):
                _fail(
                    "invalid_window",
                    f"{key} must be HH:MM",
                    rule_id=rule_id,
                    field=f"when.time_window.{key}",
                )
    if "rate" in when:
        rate = when["rate"]
        if not isinstance(rate, dict):
            _fail("type_mismatch", "rate must be a mapping", rule_id=rule_id, field="when.rate")
        if set(rate) - {"max_calls", "per_seconds", "tool"}:
            _fail("unknown_field", "unknown rate field", rule_id=rule_id, field="when.rate")
        max_calls = rate.get("max_calls")
        per_seconds = rate.get("per_seconds")
        if not isinstance(max_calls, int) or max_calls <= 0:
            _fail(
                "invalid_limit",
                "max_calls must be a positive integer",
                rule_id=rule_id,
                field="when.rate.max_calls",
            )
        if not isinstance(per_seconds, int) or per_seconds <= 0:
            _fail(
                "invalid_limit",
                "per_seconds must be a positive integer",
                rule_id=rule_id,
                field="when.rate.per_seconds",
            )
    if "value" in when:
        value = when["value"]
        if not isinstance(value, dict):
            _fail("type_mismatch", "value must be a mapping", rule_id=rule_id, field="when.value")
        if set(value) - {"arg", "max_sum", "per_seconds"}:
            _fail("unknown_field", "unknown value field", rule_id=rule_id, field="when.value")
        if not isinstance(value.get("arg"), str):
            _fail("missing_field", "value.arg is required", rule_id=rule_id, field="when.value.arg")
        max_sum = value.get("max_sum")
        if not isinstance(max_sum, int | float) or max_sum <= 0:
            _fail(
                "invalid_limit",
                "max_sum must be positive",
                rule_id=rule_id,
                field="when.value.max_sum",
            )
        per_seconds = value.get("per_seconds")
        if per_seconds is not None and (not isinstance(per_seconds, int) or per_seconds <= 0):
            _fail(
                "invalid_limit",
                "per_seconds must be positive",
                rule_id=rule_id,
                field="when.value.per_seconds",
            )
    if "forbid_flow" in when:
        flow = when["forbid_flow"]
        if not isinstance(flow, dict) or set(flow) != {"from_server", "to_server"}:
            _fail(
                "type_mismatch",
                "forbid_flow needs from_server and to_server",
                rule_id=rule_id,
                field="when.forbid_flow",
            )
        for key in ("from_server", "to_server"):
            if not isinstance(flow[key], str) or not flow[key]:
                _fail(
                    "type_mismatch",
                    f"{key} must be a name",
                    rule_id=rule_id,
                    field=f"when.forbid_flow.{key}",
                )
    return when


def validate_rule(raw: Any) -> dict[str, Any]:
    """Check one rule and return it unchanged. Raises `RuleValidationError`."""
    if not isinstance(raw, dict):
        _fail("type_mismatch", "a rule must be a mapping")
    rule_id_raw = raw.get("id")
    rule_id = str(rule_id_raw) if rule_id_raw is not None else None
    unknown = set(raw) - RULE_FIELDS
    if unknown:
        _fail(
            "unknown_field",
            f"unknown rule field {sorted(unknown)[0]!r}",
            rule_id=rule_id,
            field=sorted(unknown)[0],
        )
    for name in ("id", "description", "when", "action", "severity"):
        if name not in raw:
            _fail("missing_field", f"{name} is required", rule_id=rule_id, field=name)
    if not isinstance(raw["id"], str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", raw["id"]):
        _fail("invalid_rule_id", "id must be lowercase with hyphens", rule_id=rule_id, field="id")
    if not isinstance(raw["description"], str) or not raw["description"].strip():
        _fail(
            "type_mismatch",
            "description must be one sentence",
            rule_id=rule_id,
            field="description",
        )
    _validate_when(raw["when"], rule_id=raw["id"])
    if raw["action"] not in ACTIONS:
        _fail(
            "invalid_action", f"unknown action {raw['action']!r}", rule_id=raw["id"], field="action"
        )
    if raw["severity"] not in SEVERITIES:
        _fail(
            "invalid_severity",
            f"unknown severity {raw['severity']!r}",
            rule_id=raw["id"],
            field="severity",
        )
    approver = raw.get("approver_role")
    if raw["action"] == OUTCOME_REQUIRE_APPROVAL:
        if approver is None:
            _fail(
                "missing_field",
                "approver_role is required for require_approval",
                rule_id=raw["id"],
                field="approver_role",
            )
        if approver not in APPROVER_ROLES:
            _fail(
                "unknown_approver_role",
                f"unknown approver role {approver!r}",
                rule_id=raw["id"],
                field="approver_role",
            )
    elif approver is not None:
        _fail(
            "unexpected_field",
            "approver_role only applies to require_approval",
            rule_id=raw["id"],
            field="approver_role",
        )
    if "message" in raw and not isinstance(raw["message"], str):
        _fail("type_mismatch", "message must be text", rule_id=raw["id"], field="message")
    return cast(dict[str, Any], raw)


def validate_pack(raw: Any) -> dict[str, Any]:
    """Check a whole pack. Raises `RuleValidationError` on the first problem."""
    if not isinstance(raw, dict):
        _fail("type_mismatch", "a pack must be a mapping")
    unknown = set(raw) - PACK_FIELDS
    if unknown:
        _fail(
            "unknown_field", f"unknown pack field {sorted(unknown)[0]!r}", field=sorted(unknown)[0]
        )
    if not isinstance(raw.get("pack"), str) or not raw["pack"]:
        _fail("missing_field", "pack is required", field="pack")
    if not isinstance(raw.get("version"), int) or raw["version"] < 1:
        _fail("missing_field", "version must be at least 1", field="version")
    rules = raw.get("rules")
    if not isinstance(rules, list) or not rules:
        _fail("missing_field", "rules must be a non-empty list", field="rules")
    seen: set[str] = set()
    for item in rules:
        rule = validate_rule(item)
        rule_id = str(rule["id"])
        if rule_id in seen:
            _fail(
                "duplicate_rule_id", f"duplicate rule id {rule_id!r}", rule_id=rule_id, field="id"
            )
        seen.add(rule_id)
    return cast(dict[str, Any], raw)


def load_pack(text: str) -> dict[str, Any]:
    """Parse YAML and validate it. The caller stores the returned document."""
    try:
        raw: Any = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise RuleValidationError("invalid_yaml", f"pack is not valid YAML: {exc}") from exc
    if isinstance(raw, dict) and isinstance(raw.get("rules"), list):
        seen: set[str] = set()
        for item in raw["rules"]:
            if isinstance(item, dict) and isinstance(item.get("id"), str):
                rule_id = item["id"]
                if rule_id in seen:
                    raise RuleValidationError(
                        "duplicate_rule_id",
                        f"duplicate rule id {rule_id!r}",
                        rule_id=rule_id,
                        field="id",
                    )
                seen.add(rule_id)
    return validate_pack(cast(Any, raw))


# ------------------------------------------------------------------------ matching


def _as_labels(value: Any) -> set[str]:
    if isinstance(value, str):
        return {value}
    if isinstance(value, list):
        return {str(item) for item in value if isinstance(item, str)}
    return set()


def _tool_matches(pattern: Any, tool: str) -> bool:
    patterns = _as_labels(pattern)
    if not patterns:
        return False
    if "*" in patterns:
        return True
    for item in patterns:
        if item.endswith(".*"):
            if tool == item[:-2] or tool.startswith(f"{item[:-2]}."):
                return True
        elif item == tool:
            return True
    return False


def _compare(actual: Any, operator: str, operand: Any) -> bool:
    try:
        if operator == "eq":
            return bool(actual == operand)
        if operator == "neq":
            return bool(actual != operand)
        if operator == "gt":
            return bool(actual > operand)
        if operator == "gte":
            return bool(actual >= operand)
        if operator == "lt":
            return bool(actual < operand)
        if operator == "lte":
            return bool(actual <= operand)
        if operator == "in":
            return actual in operand
        if operator == "not_in":
            return actual not in operand
        if operator == "matches":
            return bool(re.fullmatch(str(operand), str(actual)))
        if operator == "contains":
            if isinstance(actual, list | tuple | set):
                return operand in actual
            return str(operand) in str(actual)
        if operator == "exists":
            return (actual is not None) is bool(operand)
    except TypeError:
        return False
    return False


def _match_value(actual: Any, constraint: Any) -> bool:
    if isinstance(constraint, dict) and len(constraint) == 1:
        operator, operand = next(iter(constraint.items()))
        return _compare(actual, str(operator), operand)
    return bool(actual == constraint)


def _match_agent(pattern: Any, agent_name: str, agent_id: str) -> bool:
    if isinstance(pattern, dict):
        return any(
            _compare(candidate, str(operator), operand)
            for operator, operand in pattern.items()
            for candidate in (agent_name, agent_id)
        )
    return bool({agent_name, agent_id} & _as_labels(pattern))


def _match_window(window: dict[str, Any], moment: datetime) -> bool:
    days = window.get("days")
    if days is not None and moment.strftime("%a").lower() not in days:
        return False
    start = window.get("start")
    end = window.get("end")
    if start is None and end is None:
        return True
    minutes = moment.hour * 60 + moment.minute
    start_minutes = _minutes(start) if start else 0
    end_minutes = _minutes(end) if end else 24 * 60
    if start_minutes <= end_minutes:
        return start_minutes <= minutes <= end_minutes
    return minutes >= start_minutes or minutes <= end_minutes


def _minutes(value: str) -> int:
    hour, minute = value.split(":")
    return int(hour) * 60 + int(minute)


def _counter_key(payload: dict[str, Any], rule_id: str) -> tuple[str, str]:
    return (str(payload.get("project_id") or "unknown"), rule_id)


def _match_rate(payload: dict[str, Any], rule: dict[str, Any], now: float) -> bool:
    rate = rule["when"]["rate"]
    if "tool" in rate and not _tool_matches(rate["tool"], str(payload.get("tool", ""))):
        return False
    counter = _COUNTERS.setdefault(_counter_key(payload, str(rule["id"])), _Counter())
    window = float(rate["per_seconds"])
    while counter.calls and counter.calls[0] <= now - window:
        counter.calls.popleft()
    counter.calls.append(now)
    return len(counter.calls) > int(rate["max_calls"])


def _match_value_limit(payload: dict[str, Any], rule: dict[str, Any], now: float) -> bool:
    value = rule["when"]["value"]
    arguments = payload.get("arguments")
    raw = arguments.get(value["arg"]) if isinstance(arguments, dict) else None
    if not isinstance(raw, int | float) or isinstance(raw, bool):
        return False
    counter = _COUNTERS.setdefault(_counter_key(payload, str(rule["id"])), _Counter())
    window = float(value.get("per_seconds") or _SECONDS_PER_DAY)
    while counter.values and counter.values[0][0] <= now - window:
        counter.values.popleft()
    total = sum(item[1] for item in counter.values) + float(raw)
    counter.values.append((now, float(raw)))
    return total > float(value["max_sum"])


def _match_rule(
    payload: dict[str, Any], rule: dict[str, Any], moment: datetime, now: float
) -> bool:
    when = rule["when"]
    if "tool" in when and not _tool_matches(when["tool"], str(payload.get("tool", ""))):
        return False
    if "agent" in when and not _match_agent(
        when["agent"], str(payload.get("agent", "")), str(payload.get("agent_id", ""))
    ):
        return False
    if "requester_role" in when and str(
        payload.get("requester_role", "")
    ) not in _as_labels(when["requester_role"]):
        return False
    if "task_scope" in when:
        scope = _as_labels(payload.get("task_scope"))
        if not scope & _as_labels(when["task_scope"]):
            return False
    if "args" in when:
        arguments = payload.get("arguments")
        if not isinstance(arguments, dict):
            return False
        for name, constraint in when["args"].items():
            if name not in arguments:
                if not (isinstance(constraint, dict) and constraint.get("exists") is False):
                    return False
                continue
            if not _match_value(arguments[name], constraint):
                return False
    if "context" in when:
        context = payload.get("context")
        if not isinstance(context, dict):
            return False
        for name, expected in when["context"].items():
            if not _match_value(context.get(name), expected):
                return False
    if "time_window" in when and not _match_window(when["time_window"], moment):
        return False
    # A dry run must not consume the live rate and value counters. A rule that
    # depends on them cannot match during a dry run; the caller is told so.
    if payload.get("dry_run"):
        if "rate" in when or "value" in when:
            return False
    else:
        if "rate" in when and not _match_rate(payload, rule, now):
            return False
        if "value" in when and not _match_value_limit(payload, rule, now):
            return False
    if "forbid_flow" in when:
        flow = when["forbid_flow"]
        context = payload.get("context")
        source = context.get("source_server") if isinstance(context, dict) else None
        if source != flow["from_server"]:
            return False
        if not _tool_matches(f"{flow['to_server']}.*", str(payload.get("tool", ""))):
            return False
    return True


def evaluate(payload: dict[str, Any]) -> RuleEvaluation:
    """Evaluate the rule list in `payload["rules"]`. Deny wins over allow."""
    raw_rules = payload.get("rules")
    if raw_rules is None:
        return RuleEvaluation(outcome=OUTCOME_ALLOW, reason="No rule matched.")
    if not isinstance(raw_rules, list):
        raise ValueError("rules must be a list")
    moment = _now(payload)
    now = _monotonic(payload)
    matched: list[tuple[str, dict[str, Any]]] = []
    for raw in raw_rules:
        rule = validate_rule(raw)
        if _match_rule(payload, rule, moment, now):
            matched.append((str(rule["id"]), rule))
    if not matched:
        return RuleEvaluation(outcome=OUTCOME_ALLOW, reason="No rule matched.")

    ids = tuple(rule_id for rule_id, _rule in matched)
    for outcome in (OUTCOME_DENY_ALWAYS, OUTCOME_DENY, OUTCOME_REQUIRE_APPROVAL, OUTCOME_ALLOW):
        winners = [rule for _rule_id, rule in matched if rule["action"] == outcome]
        if not winners:
            continue
        winner = max(winners, key=lambda rule: SEVERITY_RANK[str(rule["severity"])])
        reason = str(winner.get("message") or winner["description"])
        return RuleEvaluation(
            outcome=outcome,
            reason=reason,
            matched_rule_ids=ids,
            severity=str(winner["severity"]),
        )
    return RuleEvaluation(outcome=OUTCOME_ALLOW, reason="No rule matched.", matched_rule_ids=ids)


__all__ = [
    "OUTCOME_ALLOW",
    "OUTCOME_DENY",
    "OUTCOME_DENY_ALWAYS",
    "OUTCOME_REQUIRE_APPROVAL",
    "RuleEvaluation",
    "RuleValidationError",
    "evaluate",
    "load_pack",
    "reset_counters",
    "validate_pack",
    "validate_rule",
]
