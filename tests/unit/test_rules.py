"""Backend B rule engine: schema checks, precedence and limits."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from custos.core.rules import (
    RuleValidationError,
    evaluate,
    load_pack,
    reset_counters,
    validate_pack,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PACKS = REPO_ROOT / "packs"


def _rule(**overrides: Any) -> dict[str, Any]:
    rule: dict[str, Any] = {
        "id": "test-rule",
        "description": "A test rule.",
        "when": {"tool": "crm.refund"},
        "action": "deny",
        "severity": "high",
    }
    rule.update(overrides)
    return rule


def _payload(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "project_id": "project-1",
        "tool": "crm.refund",
        "agent": "refund-bot",
        "agent_id": "agent-1",
        "arguments": {"amount": 42},
        "requester_role": "call_centre_supervisor",
        "task_scope": ["customer"],
        "context": {"untrusted_content": False, "source_server": "crm"},
        "rules": [],
    }
    body.update(overrides)
    return body


def test_a_valid_pack_loads() -> None:
    pack = load_pack((PACKS / "call-centre-v1.yaml").read_text(encoding="utf-8"))
    assert pack["pack"] == "call-centre"
    assert len(pack["rules"]) == 3


def test_both_shipped_packs_load() -> None:
    for name in ("call-centre-v1.yaml", "tyre-factory-v1.yaml"):
        pack = load_pack((PACKS / name).read_text(encoding="utf-8"))
        assert pack["rules"]


def test_unknown_field_is_rejected() -> None:
    with pytest.raises(RuleValidationError) as caught:
        validate_pack({"pack": "p", "version": 1, "rules": [_rule(surprise=True)]})
    assert caught.value.code == "unknown_field"
    assert caught.value.rule_id == "test-rule"


def test_empty_when_is_rejected() -> None:
    with pytest.raises(RuleValidationError) as caught:
        validate_pack({"pack": "p", "version": 1, "rules": [_rule(when={})]})
    assert caught.value.code == "empty_when"


def test_duplicate_id_is_rejected() -> None:
    with pytest.raises(RuleValidationError) as caught:
        validate_pack({"pack": "p", "version": 1, "rules": [_rule(), _rule()]})
    assert caught.value.code == "duplicate_rule_id"


def test_invalid_action_and_severity_are_rejected() -> None:
    with pytest.raises(RuleValidationError) as caught:
        validate_pack({"pack": "p", "version": 1, "rules": [_rule(action="block")]})
    assert caught.value.code == "invalid_action"

    with pytest.raises(RuleValidationError) as caught:
        validate_pack({"pack": "p", "version": 1, "rules": [_rule(severity="urgent")]})
    assert caught.value.code == "invalid_severity"


def test_two_operators_on_one_value_are_rejected() -> None:
    with pytest.raises(RuleValidationError) as caught:
        validate_pack(
            {
                "pack": "p",
                "version": 1,
                "rules": [_rule(when={"tool": "t", "args": {"x": {"gt": 1, "lt": 5}}})],
            }
        )
    assert caught.value.code == "invalid_operator"


def test_require_approval_needs_the_approver_role() -> None:
    with pytest.raises(RuleValidationError) as caught:
        validate_pack({"pack": "p", "version": 1, "rules": [_rule(action="require_approval")]})
    assert caught.value.code == "missing_field"


def test_deny_always_beats_deny_and_allow() -> None:
    rules = [
        _rule(id="allow-it", action="allow", severity="low"),
        _rule(id="deny-it", action="deny", severity="medium"),
        _rule(id="never", action="deny_always", severity="critical"),
    ]
    result = evaluate(_payload(rules=rules))
    assert result.outcome == "deny_always"
    assert set(result.matched_rule_ids) == {"allow-it", "deny-it", "never"}


def test_deny_beats_approval_and_allow() -> None:
    rules = [
        _rule(id="hold", action="require_approval", approver_role="approver"),
        _rule(id="stop", action="deny"),
    ]
    assert evaluate(_payload(rules=rules)).outcome == "deny"


def test_no_matching_rule_allows() -> None:
    assert evaluate(_payload(rules=[_rule(when={"tool": "other.tool"})])).outcome == "allow"


def test_args_operators_match_the_argument() -> None:
    rule = _rule(when={"tool": "crm.refund", "args": {"amount": {"gt": 5000}}})
    assert evaluate(_payload(arguments={"amount": 6000}, rules=[rule])).outcome == "deny"
    assert evaluate(_payload(arguments={"amount": 5000}, rules=[rule])).outcome == "allow"


def test_requester_role_and_task_scope_limit_a_rule() -> None:
    rule = _rule(
        when={
            "tool": "crm.refund",
            "requester_role": "call_centre_supervisor",
            "task_scope": ["customer"],
        }
    )
    assert evaluate(_payload(rules=[rule])).outcome == "deny"
    assert evaluate(_payload(requester_role="viewer", rules=[rule])).outcome == "allow"
    assert evaluate(_payload(task_scope=["billing"], rules=[rule])).outcome == "allow"


def test_forbid_flow_matches_source_and_target_server() -> None:
    rule = _rule(
        when={
            "tool": "mail.send",
            "forbid_flow": {"from_server": "crm", "to_server": "mail"},
        },
        action="deny_always",
        severity="critical",
    )
    assert (
        evaluate(_payload(tool="mail.send", context={"source_server": "crm"}, rules=[rule])).outcome
        == "deny_always"
    )
    assert (
        evaluate(
            _payload(tool="mail.send", context={"source_server": "script_engine"}, rules=[rule])
        ).outcome
        == "allow"
    )
    assert (
        evaluate(
            _payload(tool="crm.refund", context={"source_server": "crm"}, rules=[rule])
        ).outcome
        == "allow"
    )


def test_rate_limit_fires_after_the_allowed_calls() -> None:
    reset_counters()
    rule = _rule(when={"tool": "crm.refund", "rate": {"max_calls": 2, "per_seconds": 60}})
    payload = _payload(rules=[rule], monotonic=1000.0)
    assert evaluate(payload).outcome == "allow"
    assert evaluate(payload).outcome == "allow"
    assert evaluate(payload).outcome == "deny"
    reset_counters()


def test_value_limit_sums_the_window() -> None:
    reset_counters()
    rule = _rule(
        when={
            "tool": "crm.refund",
            "value": {"arg": "amount", "max_sum": 5000, "per_seconds": 3600},
        }
    )
    payload = _payload(rules=[rule], monotonic=2000.0)
    assert evaluate({**payload, "arguments": {"amount": 3000}}).outcome == "allow"
    assert evaluate({**payload, "arguments": {"amount": 3000}}).outcome == "deny"
    reset_counters()


def test_time_window_matches_the_clock() -> None:
    from datetime import UTC, datetime

    rule = _rule(
        when={
            "tool": "crm.refund",
            "time_window": {"days": ["mon"], "start": "09:00", "end": "17:00"},
        }
    )
    inside = datetime(2026, 12, 14, 10, 0, tzinfo=UTC)  # Monday
    outside = datetime(2026, 12, 14, 20, 0, tzinfo=UTC)
    assert evaluate(_payload(rules=[rule], now=inside)).outcome == "deny"
    assert evaluate(_payload(rules=[rule], now=outside)).outcome == "allow"
