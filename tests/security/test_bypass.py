"""Bypass detection: a reported execution must match a consumed authorization."""

from __future__ import annotations

import uuid
from typing import Any

import httpx

from custos.core.gate import hash_arguments
from tests.conftest import Tenant, sign_in

ARGUMENTS = {"amount": 42}


def _gate_payload() -> dict[str, Any]:
    return {
        "tool": "crm.refund",
        "arguments": ARGUMENTS,
        "requester": {
            "external_id": "operator-7",
            "operator_role": "call_centre_supervisor",
            "asserted_by": "support-app",
        },
        "task": {"task_id": "task-1", "scope": ["customer"]},
    }


async def _agent_key(client: httpx.AsyncClient) -> str:
    created = await client.post(
        "/admin/agents",
        json={"name": "bypass-bot", "owner": "Ops", "environment": "production"},
    )
    assert created.status_code == 201, created.text
    body = created.json()
    granted = await client.put(
        f"/admin/agents/{body['agent']['id']}/permissions",
        json={
            "permissions": [
                {"tool": "crm.refund", "action": "execute", "data_scope": ["customer"]}
            ]
        },
    )
    assert granted.status_code == 200, granted.text
    return str(body["api_key"])


async def _allowed_and_consumed(
    client: httpx.AsyncClient, agent_key: str, project_key: str
) -> tuple[str, str]:
    gate = await client.post(
        "/v1/gate/check",
        headers={"Authorization": f"Bearer {agent_key}", "Idempotency-Key": "bypass-1"},
        json=_gate_payload(),
    )
    assert gate.status_code == 200, gate.text
    token = str(gate.json()["authorization"]["token"])
    consumed = await client.post(
        "/v1/tools/consume",
        headers={"Authorization": f"Bearer {project_key}"},
        json={
            "authorization": token,
            "tool": "crm.refund",
            "arguments_hash": hash_arguments(ARGUMENTS),
        },
    )
    assert consumed.status_code == 200, consumed.text
    return str(consumed.json()["execution_id"]), token


async def test_a_matching_report_is_recorded(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    agent_key = await _agent_key(client)
    execution_id, _token = await _allowed_and_consumed(client, agent_key, tenant.key)

    response = await client.post(
        "/v1/tools/report",
        headers={"Authorization": f"Bearer {tenant.key}"},
        json={"execution_id": execution_id, "tool": "crm.refund"},
    )
    assert response.status_code == 202, response.text
    assert response.json()["recorded"] is True
    assert response.json()["bypass"] is False


async def test_an_unknown_execution_is_a_bypass(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    response = await client.post(
        "/v1/tools/report",
        headers={"Authorization": f"Bearer {tenant.key}"},
        json={"execution_id": str(uuid.uuid4()), "tool": "crm.refund"},
    )
    assert response.status_code == 202, response.text
    assert response.json()["recorded"] is False
    assert response.json()["bypass"] is True

    alerts = await client.get("/admin/alerts")
    types = {item["type"] for item in alerts.json()["alerts"]}
    assert "tool_execution_without_authorization" in types


async def test_a_report_for_another_tool_is_not_recorded(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    agent_key = await _agent_key(client)
    execution_id, _token = await _allowed_and_consumed(client, agent_key, tenant.key)

    response = await client.post(
        "/v1/tools/report",
        headers={"Authorization": f"Bearer {tenant.key}"},
        json={"execution_id": execution_id, "tool": "mail.send"},
    )
    assert response.status_code == 202
    assert response.json()["recorded"] is False
    assert response.json()["bypass"] is False
