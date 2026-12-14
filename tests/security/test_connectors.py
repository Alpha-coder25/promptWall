"""Backend B connector: consume, credential scope and token passthrough."""

from __future__ import annotations

import uuid
from typing import Any

import httpx
import respx

from custos.core.connectors import Connector, find_passthrough
from tests.conftest import Tenant, sign_in

SERVER_URL = "https://93.184.216.34/mcp"
CLEAN = "Refund one customer order."


def test_find_passthrough_flags_common_credentials() -> None:
    assert find_passthrough({"note": "use sk-abcdefgh12345678"}, "") is not None
    assert find_passthrough({"header": "Bearer abcdefgh12345678"}, "") is not None
    assert find_passthrough({"note": "a normal customer note"}, "vault/crm") is None
    assert find_passthrough({"note": "vault/crm"}, "vault/crm") == "vault/crm"


def test_the_connector_owns_only_its_server() -> None:
    connector = Connector(server_name="crm", credential="vault/crm")
    assert connector.owns("crm.refund")
    assert not connector.owns("mail.send")


def _gate_payload() -> dict[str, Any]:
    return {
        "tool": "crm.refund",
        "arguments": {"amount": 42},
        "requester": {
            "external_id": "operator-7",
            "operator_role": "call_centre_supervisor",
            "asserted_by": "support-app",
        },
        "task": {"task_id": "task-1", "scope": ["customer"]},
    }


async def _approved_server_and_agent(client: httpx.AsyncClient) -> str:
    created = await client.post(
        "/admin/agents",
        json={"name": "connector-bot", "owner": "Ops", "environment": "production"},
    )
    assert created.status_code == 201, created.text
    body = created.json()
    granted = await client.put(
        f"/admin/agents/{body['agent']['id']}/permissions",
        json={
            "permissions": [{"tool": "crm.refund", "action": "execute", "data_scope": ["customer"]}]
        },
    )
    assert granted.status_code == 200, granted.text

    server = await client.post(
        "/admin/tool-servers",
        json={"name": "crm", "url": SERVER_URL, "credential_ref": "vault/crm"},
    )
    assert server.status_code == 201, server.text
    with respx.mock:
        respx.get(SERVER_URL).mock(
            return_value=httpx.Response(
                200, json={"tools": [{"name": "refund", "description": CLEAN}]}
            )
        )
        discovered = await client.post(
            f"/admin/tool-servers/{server.json()['server']['id']}/discover"
        )
    assert discovered.status_code == 200, discovered.text
    definition_id = discovered.json()["definitions"][0]["id"]

    await sign_in(client, "approver")
    approved = await client.post(f"/admin/tool-definitions/{definition_id}/approve")
    assert approved.status_code == 200, approved.text
    return str(body["api_key"])


async def _authorization(client: httpx.AsyncClient, agent_key: str) -> str:
    response = await client.post(
        "/v1/gate/check",
        headers={"Authorization": f"Bearer {agent_key}", "Idempotency-Key": f"conn-{uuid.uuid4()}"},
        json=_gate_payload(),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["decision"] == "allow", body
    return str(body["authorization"]["token"])


async def test_a_valid_authorization_runs_once(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    agent_key = await _approved_server_and_agent(client)
    token = await _authorization(client, agent_key)

    headers = {"Authorization": f"Bearer {tenant.key}"}
    first = await client.post(
        "/v1/tools/invoke",
        headers=headers,
        json={
            "server": "crm",
            "tool": "crm.refund",
            "arguments": {"amount": 42},
            "authorization": token,
        },
    )
    assert first.status_code == 200, first.text
    assert first.json()["executed"] is True
    assert first.json()["server"] == "crm"
    assert first.json()["execution_id"]

    replay = await client.post(
        "/v1/tools/invoke",
        headers=headers,
        json={
            "server": "crm",
            "tool": "crm.refund",
            "arguments": {"amount": 42},
            "authorization": token,
        },
    )
    assert replay.status_code == 409


async def test_no_authorization_means_no_action(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    await _approved_server_and_agent(client)
    response = await client.post(
        "/v1/tools/invoke",
        headers={"Authorization": f"Bearer {tenant.key}"},
        json={
            "server": "crm",
            "tool": "crm.refund",
            "arguments": {"amount": 42},
            "authorization": "not-a-token",
        },
    )
    assert response.status_code == 401


async def test_a_passed_in_credential_is_refused(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    agent_key = await _approved_server_and_agent(client)
    token = await _authorization(client, agent_key)
    response = await client.post(
        "/v1/tools/invoke",
        headers={"Authorization": f"Bearer {tenant.key}"},
        json={
            "server": "crm",
            "tool": "crm.refund",
            "arguments": {"amount": 42, "note": "Bearer sk-abcdefgh12345678"},
            "authorization": token,
        },
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "token_passthrough"

    alerts = await client.get("/admin/alerts")
    assert any(item["type"] == "token_passthrough" for item in alerts.json()["alerts"])
