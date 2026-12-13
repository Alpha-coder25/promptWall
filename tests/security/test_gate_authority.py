"""Day 4 gate and effective authority.

Done when: an ungranted tool is denied, a high-role requester cannot widen the agent,
and a narrow task scope blocks a granted tool. The gate also records every decision.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from sqlalchemy import select

from custos.core.authority import (
    REASON_AGENT_NOT_ACTIVE,
    REASON_SCOPE_OUTSIDE_GRANT,
    REASON_SCOPE_OUTSIDE_REQUESTER,
    REASON_SCOPE_OUTSIDE_TASK,
    REASON_TOOL_NOT_GRANTED,
    REASON_WITHIN_AUTHORITY,
    AuthorityInput,
    Grant,
    evaluate_authority,
)
from custos.core.gate import hash_arguments
from custos.storage.models import IdempotencyKey, RequesterProfile, ToolCall
from custos.storage.repositories import create_agent, replace_agent_permissions
from tests.conftest import Tenant

REFUND_GRANT = {
    "tool_name": "crm.refund",
    "action": "execute",
    "data_scope": ["customer"],
}


def _authority(**overrides: Any) -> Any:
    values: dict[str, Any] = {
        "tool": "crm.refund",
        "agent_status": "active",
        "grants": (
            Grant(
                tool_name="crm.refund",
                action="execute",
                data_scope=("customer",),
            ),
        ),
        "operator_role": "call_centre_supervisor",
        "requester_scopes": (),
        "task_scope": ("customer",),
        "asserted_data_scope": (),
    }
    values.update(overrides)
    return evaluate_authority(AuthorityInput(**values))


def test_call_inside_all_three_scopes_is_allowed() -> None:
    result = _authority()
    assert result.allowed is True
    assert result.reason_code == REASON_WITHIN_AUTHORITY
    assert result.effective_scope == ("customer",)


def test_ungranted_tool_is_denied() -> None:
    result = _authority(tool="payments.transfer")
    assert result.allowed is False
    assert result.reason_code == REASON_TOOL_NOT_GRANTED


def test_high_role_requester_cannot_widen_the_agent() -> None:
    # The requester claims a powerful operator role, but the agent only holds one grant.
    result = _authority(operator_role="org_admin", tool="payments.transfer")
    assert result.allowed is False
    assert result.reason_code == REASON_TOOL_NOT_GRANTED


def test_narrow_task_scope_blocks_a_granted_tool() -> None:
    result = _authority(task_scope=("invoice",))
    assert result.allowed is False
    assert result.reason_code == REASON_SCOPE_OUTSIDE_TASK


def test_requester_scope_narrows_the_grant() -> None:
    result = _authority(requester_scopes=("invoice",))
    assert result.allowed is False
    assert result.reason_code == REASON_SCOPE_OUTSIDE_REQUESTER


def test_asserted_scope_outside_the_grant_is_denied() -> None:
    result = _authority(asserted_data_scope=("payroll",))
    assert result.allowed is False
    assert result.reason_code == REASON_SCOPE_OUTSIDE_GRANT


def test_inactive_agent_is_denied_first() -> None:
    result = _authority(agent_status="quarantined")
    assert result.allowed is False
    assert result.reason_code == REASON_AGENT_NOT_ACTIVE


def test_argument_hash_ignores_key_order() -> None:
    left = hash_arguments({"b": 2, "a": {"y": 1, "x": [1, 2]}})
    right = hash_arguments({"a": {"x": [1, 2], "y": 1}, "b": 2})
    assert left == right
    assert left != hash_arguments({"b": 2, "a": {"y": 1, "x": [2, 1]}})


async def _agent_with_grants(
    app: object, tenant: Tenant, grants: list[dict[str, Any]], name: str = "refund-bot"
) -> str:
    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        agent, raw_key = await create_agent(
            session,
            project_id=tenant.project.id,
            name=name,
            owner="Customer Operations",
            environment="production",
        )
        await replace_agent_permissions(
            session,
            project_id=tenant.project.id,
            agent_id=agent.id,
            permissions=grants,
            created_by=None,
        )
    return raw_key


def _payload(
    *,
    tool: str = "crm.refund",
    operator_role: str = "call_centre_supervisor",
    task_scope: list[str] | None = None,
    data_scope: list[str] | None = None,
    arguments: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "tool": tool,
        "arguments": arguments if arguments is not None else {"amount": 42},
        "requester": {
            "external_id": "operator-7",
            "operator_role": operator_role,
            "asserted_by": "support-app",
        },
        "task": {
            "task_id": "task-1",
            "scope": task_scope if task_scope is not None else ["customer"],
        },
        "context": {"data_scope": data_scope if data_scope is not None else []},
    }


async def _gate(
    client: httpx.AsyncClient,
    key: str,
    *,
    tool: str = "crm.refund",
    operator_role: str = "call_centre_supervisor",
    task_scope: list[str] | None = None,
    data_scope: list[str] | None = None,
    arguments: dict[str, Any] | None = None,
    idempotency_key: str = "test-key-1",
) -> httpx.Response:
    return await client.post(
        "/v1/gate/check",
        headers={"Authorization": f"Bearer {key}", "Idempotency-Key": idempotency_key},
        json=_payload(
            tool=tool,
            operator_role=operator_role,
            task_scope=task_scope,
            data_scope=data_scope,
            arguments=arguments,
        ),
    )


async def _tool_calls(app: object) -> list[ToolCall]:
    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        return list((await session.execute(select(ToolCall))).scalars().all())


async def test_granted_tool_is_allowed_and_recorded(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])

    response = await _gate(client, key)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["decision"] == "allow"
    assert body["matched_rule_ids"] == []
    authorization = body["authorization"]
    assert authorization is not None
    assert authorization["token"]
    assert authorization["kind"] == "normal"

    calls = await _tool_calls(app)
    assert len(calls) == 1
    call = calls[0]
    assert str(call.id) == body["tool_call_id"]
    assert call.tool_name == "crm.refund"
    assert call.decision == "allow"
    assert call.arguments_hash == hash_arguments({"amount": 42})
    assert call.row_hash is not None


async def test_ungranted_tool_is_denied_and_recorded(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])

    response = await _gate(client, key, tool="payments.transfer", task_scope=["customer"])
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["decision"] == "deny"
    assert "no grant" in body["reason"].lower()

    calls = await _tool_calls(app)
    assert [call.decision for call in calls] == ["deny"]


async def test_high_role_requester_cannot_widen_the_agent_via_api(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])

    response = await _gate(client, key, tool="payments.transfer", operator_role="org_admin")
    assert response.status_code == 200, response.text
    assert response.json()["decision"] == "deny"


async def test_narrow_task_scope_blocks_a_granted_tool_via_api(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])

    response = await _gate(client, key, task_scope=["invoice"])
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["decision"] == "deny"
    assert "task scope" in body["reason"].lower()


async def test_requester_profile_scope_narrows_the_grant(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])
    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        session.add(
            RequesterProfile(
                project_id=tenant.project.id,
                external_id="operator-7",
                operator_role="call_centre_supervisor",
                scopes=["invoice"],
            )
        )
        await session.commit()

    response = await _gate(client, key)
    assert response.status_code == 200, response.text
    assert response.json()["decision"] == "deny"


async def test_unknown_agent_key_gets_401(client: httpx.AsyncClient, tenant: Tenant) -> None:
    response = await _gate(client, "cst_agent_not-a-real-key")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_api_key"


async def test_each_decision_chains_to_the_previous_one(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])
    assert (await _gate(client, key, idempotency_key="chain-1")).status_code == 200
    assert (
        await _gate(client, key, tool="payments.transfer", idempotency_key="chain-2")
    ).status_code == 200

    calls = await _tool_calls(app)
    assert len(calls) == 2
    first, second = sorted(calls, key=lambda call: call.created_at)
    assert first.prev_hash is None
    assert second.prev_hash == first.row_hash
    assert second.row_hash != first.row_hash


async def test_gate_rejects_an_empty_tool(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])
    payload = {
        "tool": "",
        "arguments": {},
        "requester": {
            "external_id": "operator-7",
            "operator_role": "call_centre_supervisor",
            "asserted_by": "support-app",
        },
        "task": {"task_id": "task-1", "scope": ["customer"]},
    }
    response = await client.post(
        "/v1/gate/check",
        headers={"Authorization": f"Bearer {key}"},
        json=payload,
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


async def test_missing_idempotency_key_is_rejected(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])

    response = await client.post(
        "/v1/gate/check",
        headers={"Authorization": f"Bearer {key}"},
        json=_payload(),
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"
    assert await _tool_calls(app) == []


async def test_same_key_returns_the_first_decision(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])

    first = await _gate(client, key, idempotency_key="repeat-1")
    second = await _gate(client, key, idempotency_key="repeat-1")
    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert second.json() == first.json()
    assert second.headers.get("X-Custos-Replay") == "true"
    assert first.headers.get("X-Custos-Replay") is None

    calls = await _tool_calls(app)
    assert len(calls) == 1
    assert str(calls[0].id) == first.json()["tool_call_id"]


async def test_same_key_with_changed_arguments_conflicts(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])

    assert (await _gate(client, key, idempotency_key="changed-1")).status_code == 200
    response = await _gate(client, key, arguments={"amount": 43}, idempotency_key="changed-1")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"
    assert len(await _tool_calls(app)) == 1


async def test_same_key_with_changed_task_conflicts(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])

    assert (await _gate(client, key, idempotency_key="changed-2")).status_code == 200
    response = await _gate(client, key, task_scope=["invoice"], idempotency_key="changed-2")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


async def test_different_key_records_a_new_call(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])

    first = await _gate(client, key, idempotency_key="new-1")
    second = await _gate(client, key, idempotency_key="new-2")
    assert first.json()["tool_call_id"] != second.json()["tool_call_id"]
    assert second.headers.get("X-Custos-Replay") is None
    assert len(await _tool_calls(app)) == 2


async def test_expired_key_is_decided_again(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])
    first = await _gate(client, key, idempotency_key="old-1")

    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        record = (await session.execute(select(IdempotencyKey))).scalar_one()
        record.expires_at = datetime.now(UTC) - timedelta(hours=1)
        await session.commit()

    second = await _gate(client, key, idempotency_key="old-1")
    assert second.status_code == 200, second.text
    assert second.headers.get("X-Custos-Replay") is None
    assert second.json()["tool_call_id"] != first.json()["tool_call_id"]
    assert len(await _tool_calls(app)) == 2

    async with db.session() as session:
        records = list((await session.execute(select(IdempotencyKey))).scalars().all())
    assert len(records) == 1
