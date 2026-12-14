"""Backend B rule activation and its effect on the gate."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import httpx

from tests.conftest import Tenant, sign_in

REPO_ROOT = Path(__file__).resolve().parents[2]
PACK = (REPO_ROOT / "packs" / "call-centre-v1.yaml").read_text(encoding="utf-8")


def _gate_payload(amount: int) -> dict[str, Any]:
    return {
        "tool": "crm.issue_refund",
        "arguments": {"amount": amount},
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
        json={"name": "rules-bot", "owner": "Ops", "environment": "production"},
    )
    assert created.status_code == 201, created.text
    body = created.json()
    granted = await client.put(
        f"/admin/agents/{body['agent']['id']}/permissions",
        json={
            "permissions": [
                {"tool": "crm.issue_refund", "action": "execute", "data_scope": ["customer"]}
            ]
        },
    )
    assert granted.status_code == 200, granted.text
    return str(body["api_key"])


async def _activate(client: httpx.AsyncClient, *, single_admin: bool = True) -> httpx.Response:
    return await client.post(
        "/admin/rules/activate",
        json={"pack_yaml": PACK, "single_admin_exception": single_admin},
    )


async def test_policy_admin_activates_a_pack(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    response = await _activate(client)
    assert response.status_code == 201, response.text
    pack = response.json()["pack"]
    assert pack["pack"] == "call-centre"
    assert pack["version"] == 1
    assert pack["active"] is True
    assert pack["created_by"] == role_users["policy_admin"]

    listed = await client.get("/admin/rules")
    assert listed.status_code == 200
    assert listed.json()["packs"][0]["rule_ids"] == [
        "refund-cap",
        "no-customer-data-to-email",
        "script-compliance",
    ]


async def test_a_viewer_cannot_activate(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await sign_in(client, "viewer")
    response = await _activate(client)
    assert response.status_code == 403


async def test_self_activation_needs_the_documented_exception(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    refused = await _activate(client, single_admin=False)
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "self_activation"
    accepted = await _activate(client)
    assert accepted.status_code == 201


async def test_a_bad_pack_is_rejected_and_none_becomes_active(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    response = await client.post(
        "/admin/rules/activate",
        json={
            "pack_yaml": "pack: broken\nversion: 1\nrules:\n  - id: x\n    description: d\n"
            "    when: {}\n    action: deny\n    severity: high\n",
            "single_admin_exception": True,
        },
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_rule_pack"

    active = await client.get("/admin/rules/active")
    assert active.status_code == 200
    assert active.json()["pack"] is None


DENY_REFUNDS = """pack: deny-refunds
version: 1
rules:
  - id: no-refunds
    description: No refunds in this test.
    when:
      tool: crm.issue_refund
    action: deny
    severity: high
"""


async def test_a_dry_run_reports_changed_decisions(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    await _activate(client)
    agent_key = await _agent_key(client)
    for amount, key in ((1000, "dry-allow"), (6000, "dry-hold")):
        response = await client.post(
            "/v1/gate/check",
            headers={"Authorization": f"Bearer {agent_key}", "Idempotency-Key": key},
            json=_gate_payload(amount),
        )
        assert response.status_code == 200, response.text

    dry = await client.post(
        "/admin/rules/dry-run", json={"pack_yaml": DENY_REFUNDS, "limit": 50}
    )
    assert dry.status_code == 200, dry.text
    body = dry.json()
    assert body["evaluated"] == 2
    assert body["changed"] == 2
    assert {item["after"] for item in body["items"]} == {"deny"}
    assert body["items"][0]["matched_rule_ids"] == ["no-refunds"]

    # The dry run must not become active or change the recorded rows.
    active = await client.get("/admin/rules/active")
    assert active.json()["pack"]["pack"] == "call-centre"


async def test_rollback_restores_an_earlier_pack_as_a_new_version(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    assert (await _activate(client)).status_code == 201
    second = await client.post(
        "/admin/rules/activate",
        json={
            "pack_yaml": "pack: other\nversion: 1\nrules:\n  - id: other-rule\n"
            "    description: Another pack.\n    when: {tool: other.tool}\n"
            "    action: deny\n    severity: low\n",
            "single_admin_exception": True,
        },
    )
    assert second.status_code == 201, second.text

    listed = await client.get("/admin/rules")
    first_pack = next(
        item for item in listed.json()["packs"] if item["pack"] == "call-centre"
    )
    rollback = await client.post(
        f"/admin/rules/{first_pack['id']}/rollback",
        json={"single_admin_exception": True},
    )
    assert rollback.status_code == 200, rollback.text
    assert rollback.json()["pack"]["pack"] == "call-centre"
    assert rollback.json()["pack"]["version"] == 3
    assert rollback.json()["restored_version"] == 1

    active = await client.get("/admin/rules/active")
    assert active.json()["pack"]["pack"] == "call-centre"


async def test_the_active_pack_holds_a_large_refund(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    agent_key = await _agent_key(client)
    assert (await _activate(client)).status_code == 201

    headers = {"Authorization": f"Bearer {agent_key}", "Idempotency-Key": f"rule-{uuid.uuid4()}"}
    held = await client.post("/v1/gate/check", headers=headers, json=_gate_payload(6000))
    assert held.status_code == 200, held.text
    assert held.json()["decision"] == "needs_approval"
    assert "refund-cap" in held.json()["matched_rule_ids"]

    headers["Idempotency-Key"] = f"rule-{uuid.uuid4()}"
    small = await client.post("/v1/gate/check", headers=headers, json=_gate_payload(1000))
    assert small.status_code == 200, small.text
    assert small.json()["decision"] == "allow"
