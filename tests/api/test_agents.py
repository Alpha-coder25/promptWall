"""Day 3 agent registry and grants. Unregistered agent keys are rejected."""

from __future__ import annotations

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from starlette.requests import Request

from custos.api.auth import AuthError, require_agent
from custos.storage.models import Agent
from custos.storage.repositories import create_agent, resolve_agent_key
from tests.conftest import DEMO_PASSWORD, ROLE_EMAILS, Tenant


async def login(
    client: httpx.AsyncClient, role: str, password: str = DEMO_PASSWORD
) -> httpx.Response:
    response = await client.post(
        "/auth/login", json={"email": ROLE_EMAILS[role], "password": password}
    )
    assert response.status_code == 200
    client.headers["X-CSRF-Token"] = response.json()["csrf_token"]
    return response


async def create_agent_via_api(
    client: httpx.AsyncClient, name: str = "refund-bot"
) -> dict[str, Any]:
    response = await client.post(
        "/admin/agents",
        json={"name": name, "owner": "Customer Operations", "environment": "production"},
    )
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


async def test_policy_admin_creates_and_lists_an_agent(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    await login(client, "policy_admin")
    created = await create_agent_via_api(client)
    agent = created["agent"]
    assert agent["name"] == "refund-bot"
    assert agent["status"] == "active"
    assert created["api_key"].startswith("cst_agent_")

    listed = await client.get("/admin/agents")
    assert listed.status_code == 200
    body = listed.json()
    assert body["next_cursor"] is None
    assert [item["name"] for item in body["agents"]] == ["refund-bot"]


async def test_agent_key_is_stored_as_a_hash(
    client: httpx.AsyncClient, role_users: dict[str, str], app: object
) -> None:
    await login(client, "policy_admin")
    created = await create_agent_via_api(client)

    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        row = (await session.execute(select(Agent))).scalar_one()
    assert row.key_hash != created["api_key"]
    assert len(row.key_hash) == 64


async def test_grant_tools_then_read_agent_detail(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    await login(client, "policy_admin")
    created = await create_agent_via_api(client)
    agent_id = created["agent"]["id"]

    granted = await client.put(
        f"/admin/agents/{agent_id}/permissions",
        json={
            "permissions": [
                {
                    "tool": "crm.refund",
                    "action": "execute",
                    "data_scope": ["customer"],
                    "value_limit": {"arg": "amount", "max_sum": 500},
                }
            ]
        },
    )
    assert granted.status_code == 200, granted.text
    assert granted.json()["permissions"][0]["tool"] == "crm.refund"

    detail = await client.get(f"/admin/agents/{agent_id}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["permissions"][0]["action"] == "execute"
    assert body["permissions"][0]["data_scope"] == ["customer"]
    assert body["recent_decisions"] == []


async def test_replace_supersedes_the_old_grants(
    client: httpx.AsyncClient, role_users: dict[str, str], app: object
) -> None:
    await login(client, "policy_admin")
    created = await create_agent_via_api(client)
    agent_id = created["agent"]["id"]
    first = {"permissions": [{"tool": "crm.read", "action": "read"}]}
    second = {"permissions": [{"tool": "crm.refund", "action": "execute"}]}

    url = f"/admin/agents/{agent_id}/permissions"
    assert (await client.put(url, json=first)).status_code == 200
    assert (await client.put(url, json=second)).status_code == 200

    detail = await client.get(f"/admin/agents/{agent_id}")
    tools = [item["tool"] for item in detail.json()["permissions"]]
    assert tools == ["crm.refund"]


async def test_viewer_can_read_but_cannot_create(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    await login(client, "viewer")
    assert (await client.get("/admin/agents")).status_code == 200
    refused = await client.post(
        "/admin/agents",
        json={"name": "sneaky-bot", "owner": "attacker", "environment": "production"},
    )
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "forbidden_role"


async def test_duplicate_agent_name_is_a_conflict(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    await login(client, "policy_admin")
    await create_agent_via_api(client)
    again = await client.post(
        "/admin/agents",
        json={"name": "refund-bot", "owner": "Other", "environment": "production"},
    )
    assert again.status_code == 409


async def test_agents_do_not_cross_tenants(
    client: httpx.AsyncClient,
    role_users: dict[str, str],
    second_tenant: Tenant,
    app: object,
) -> None:
    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        other, _key = await create_agent(
            session,
            project_id=second_tenant.project.id,
            name="other-tenant-agent",
            owner="Other",
            environment="production",
        )
        other_id = other.id

    await login(client, "policy_admin")
    listed = await client.get("/admin/agents")
    assert listed.json()["agents"] == []
    assert (await client.get(f"/admin/agents/{other_id}")).status_code == 404


async def test_unknown_agent_id_is_404(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    await login(client, "viewer")
    assert (await client.get(f"/admin/agents/{uuid.uuid4()}")).status_code == 404


def _agent_request(app: object, token: str) -> Request:
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/v1/gate/check",
            "query_string": b"",
            "headers": [(b"authorization", f"Bearer {token}".encode())],
            "app": app,
        }
    )


async def test_unregistered_agent_key_gets_401(
    client: httpx.AsyncClient, role_users: dict[str, str], app: object
) -> None:
    await login(client, "policy_admin")
    created = await create_agent_via_api(client)
    db = app.state.db  # type: ignore[attr-defined]

    async with db.session() as session:
        assert await resolve_agent_key(session, created["api_key"]) is not None
        assert await resolve_agent_key(session, "cst_agent_not-a-real-key") is None

    with pytest.raises(AuthError):
        await require_agent(_agent_request(app, "cst_agent_not-a-real-key"))
    with pytest.raises(AuthError):
        await require_agent(_agent_request(app, "pw_live_project-key-is-not-an-agent"))
