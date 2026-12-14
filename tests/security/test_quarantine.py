"""Day 11: quarantine and release an agent.

A quarantined agent key is refused at the gate until an Approver releases it. Each
change writes one alert and is idempotent, so a retry with the same key returns the
first result.
"""

from __future__ import annotations

import uuid
from typing import Any

import httpx
from sqlalchemy import select

from custos.storage.models import Alert
from tests.conftest import Tenant, sign_in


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
        "context": {"data_scope": []},
    }


async def _create_agent_with_grant(client: httpx.AsyncClient) -> tuple[str, str]:
    await sign_in(client, "policy_admin")
    created = await client.post(
        "/admin/agents",
        json={"name": "quarantine-bot", "owner": "Ops", "environment": "production"},
    )
    assert created.status_code == 201, created.text
    body = created.json()
    agent_id = body["agent"]["id"]
    granted = await client.put(
        f"/admin/agents/{agent_id}/permissions",
        json={
            "permissions": [
                {
                    "tool": "crm.refund",
                    "action": "execute",
                    "data_scope": ["customer"],
                }
            ]
        },
    )
    assert granted.status_code == 200, granted.text
    return agent_id, body["api_key"]


async def test_quarantine_refuses_the_key_until_release(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    agent_id, agent_key = await _create_agent_with_grant(client)

    await sign_in(client, "approver")
    quarantine = await client.post(
        f"/admin/agents/{agent_id}/quarantine",
        json={"reason": "Prompt injection escaped the sandbox."},
        headers={"Idempotency-Key": f"quarantine-{uuid.uuid4()}"},
    )
    assert quarantine.status_code == 200, quarantine.text
    assert quarantine.json() == {"status": "quarantined"}

    refused = await client.post(
        "/v1/gate/check",
        headers={"Authorization": f"Bearer {agent_key}", "Idempotency-Key": "gate-1"},
        json=_gate_payload(),
    )
    assert refused.status_code == 401

    release = await client.post(
        f"/admin/agents/{agent_id}/release",
        json={"reason": "Incident reviewed and the grants were corrected."},
        headers={"Idempotency-Key": f"release-{uuid.uuid4()}"},
    )
    assert release.status_code == 200, release.text
    assert release.json() == {"status": "active"}

    allowed = await client.post(
        "/v1/gate/check",
        headers={"Authorization": f"Bearer {agent_key}", "Idempotency-Key": "gate-2"},
        json=_gate_payload(),
    )
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["decision"] == "allow"


async def test_quarantine_replay_returns_the_first_result(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    agent_id, _key = await _create_agent_with_grant(client)
    await sign_in(client, "approver")
    key = f"quarantine-{uuid.uuid4()}"
    body = {"reason": "Contained after a policy breach."}

    first = await client.post(
        f"/admin/agents/{agent_id}/quarantine", json=body, headers={"Idempotency-Key": key}
    )
    assert first.status_code == 200, first.text
    second = await client.post(
        f"/admin/agents/{agent_id}/quarantine",
        json={"reason": "A different reason."},
        headers={"Idempotency-Key": key},
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "conflict"

    replay = await client.post(
        f"/admin/agents/{agent_id}/quarantine", json=body, headers={"Idempotency-Key": key}
    )
    assert replay.status_code == 200
    assert replay.headers.get("X-Custos-Replay") == "true"
    assert replay.json() == {"status": "quarantined"}


async def test_quarantine_requires_idempotency_and_approver(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    agent_id, _key = await _create_agent_with_grant(client)

    await sign_in(client, "policy_admin")
    forbidden = await client.post(
        f"/admin/agents/{agent_id}/quarantine",
        json={"reason": "Not allowed for this role."},
        headers={"Idempotency-Key": f"quarantine-{uuid.uuid4()}"},
    )
    assert forbidden.status_code == 403

    await sign_in(client, "approver")
    missing = await client.post(f"/admin/agents/{agent_id}/quarantine", json={"reason": "No key."})
    assert missing.status_code == 400
    assert missing.json()["error"]["code"] == "invalid_request"


async def test_quarantine_and_release_write_alerts(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str], app: object
) -> None:
    agent_id, _key = await _create_agent_with_grant(client)
    await sign_in(client, "approver")

    await client.post(
        f"/admin/agents/{agent_id}/quarantine",
        json={"reason": "Contained."},
        headers={"Idempotency-Key": f"quarantine-{uuid.uuid4()}"},
    )
    await client.post(
        f"/admin/agents/{agent_id}/release",
        json={"reason": "Reviewed."},
        headers={"Idempotency-Key": f"release-{uuid.uuid4()}"},
    )

    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        alerts = list((await session.execute(select(Alert))).scalars().all())
    assert {alert.type for alert in alerts} == {"agent_quarantined", "agent_released"}
    assert all(alert.status == "open" for alert in alerts)
    assert all(alert.ref_id is not None and str(alert.ref_id) == agent_id for alert in alerts)


async def test_release_of_an_active_agent_is_a_conflict(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str]
) -> None:
    agent_id, _key = await _create_agent_with_grant(client)
    await sign_in(client, "approver")
    response = await client.post(
        f"/admin/agents/{agent_id}/release",
        json={"reason": "Nothing to release."},
        headers={"Idempotency-Key": f"release-{uuid.uuid4()}"},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"
