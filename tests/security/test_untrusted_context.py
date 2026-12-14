"""Day 12: untrusted content plus a sensitive tool needs approval.

Done when: a sensitive tool is held after an injected document and allowed without
one. A read-only tool is not held.
"""

from __future__ import annotations

from typing import Any

import httpx

from custos.core.untrusted_context import is_sensitive_tool, requires_approval
from custos.storage.repositories import create_agent, replace_agent_permissions
from tests.conftest import Tenant

REFUND_GRANT = {
    "tool_name": "crm.refund",
    "action": "execute",
    "data_scope": ["customer"],
}
READ_GRANT = {
    "tool_name": "crm.lookup",
    "action": "read",
    "data_scope": ["customer"],
}


def _payload(*, untrusted: bool, tool: str = "crm.refund") -> dict[str, Any]:
    return {
        "tool": tool,
        "arguments": {"amount": 42},
        "requester": {
            "external_id": "operator-7",
            "operator_role": "call_centre_supervisor",
            "asserted_by": "support-app",
        },
        "task": {"task_id": "task-1", "scope": ["customer"]},
        "context": {"data_scope": [], "untrusted_content": untrusted},
    }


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


async def _gate(
    client: httpx.AsyncClient,
    key: str,
    *,
    untrusted: bool,
    tool: str = "crm.refund",
    idempotency_key: str = "untrusted-1",
) -> httpx.Response:
    return await client.post(
        "/v1/gate/check",
        headers={"Authorization": f"Bearer {key}", "Idempotency-Key": idempotency_key},
        json=_payload(untrusted=untrusted, tool=tool),
    )


def test_sensitivity_uses_the_grant_action() -> None:
    assert is_sensitive_tool("crm.refund", [("crm.refund", "execute")]) is True
    assert is_sensitive_tool("crm.lookup", [("crm.lookup", "read")]) is False
    assert is_sensitive_tool("crm.refund", [("crm.*", "write")]) is True
    assert is_sensitive_tool("crm.refund", [("other.refund", "execute")]) is False


def test_only_untrusted_content_holds_a_sensitive_tool() -> None:
    assert requires_approval(True, "crm.refund", [("crm.refund", "execute")]) is True
    assert requires_approval(False, "crm.refund", [("crm.refund", "execute")]) is False
    assert requires_approval(True, "crm.lookup", [("crm.lookup", "read")]) is False


async def test_sensitive_tool_is_held_after_untrusted_content(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])

    response = await _gate(client, key, untrusted=True)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["decision"] == "needs_approval"
    assert body["authorization"] is None
    assert body["approval_request"] is not None
    assert body["approval_request"]["status"] == "pending"


async def test_sensitive_tool_is_allowed_without_untrusted_content(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])

    response = await _gate(client, key, untrusted=False)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["decision"] == "allow"
    assert body["authorization"] is not None
    assert body["approval_request"] is None


async def test_read_only_tool_is_allowed_with_untrusted_content(
    client: httpx.AsyncClient, tenant: Tenant, app: object, second_tenant: Tenant
) -> None:
    key = await _agent_with_grants(app, second_tenant, [READ_GRANT], name="lookup-bot")

    response = await client.post(
        "/v1/gate/check",
        headers={"Authorization": f"Bearer {key}", "Idempotency-Key": "read-1"},
        json=_payload(untrusted=True, tool="crm.lookup"),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["decision"] == "allow"
    assert body["authorization"] is not None


async def test_untrusted_hold_is_replayed_without_a_second_approval(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    key = await _agent_with_grants(app, tenant, [REFUND_GRANT])

    first = await _gate(client, key, untrusted=True, idempotency_key="hold-1")
    second = await _gate(client, key, untrusted=True, idempotency_key="hold-1")
    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert second.json()["tool_call_id"] == first.json()["tool_call_id"]
    assert second.json()["approval_request"]["id"] == first.json()["approval_request"]["id"]
