"""Day 10: the role matrix, CSRF, and the last Org Admin rule.

Every admin endpoint is checked against the five roles. A role that is not in the
endpoint's set gets 403 `forbidden_role`; a role in the set gets past the guard and may
then fail on the body or the lookup. Mutating cookie requests need the CSRF header, and
the old shared `ADMIN_TOKEN` no longer authenticates anything.
"""

from __future__ import annotations

import uuid
from typing import Any

import httpx
import pytest

from custos.core.authn import hash_password
from custos.core.rbac import (
    ANALYST_ROLES,
    APPROVER_ROLES,
    ORG_ADMIN_ROLES,
    POLICY_ADMIN_ROLES,
    ROLES,
    VIEW_ROLES,
)
from custos.storage.repositories import create_admin_user
from tests.conftest import (
    ADMIN_TOKEN,
    DEFAULT_POLICY,
    DEMO_PASSWORD,
    Tenant,
    sign_in,
)

AGENT_BODY = {"name": "matrix-bot", "owner": "Matrix", "environment": "production"}
PROJECT_BODY = {"name": "matrix-project"}

MATRIX: list[tuple[str, str, tuple[str, ...], dict[str, Any] | None]] = [
    ("GET", "/admin/events", VIEW_ROLES, None),
    ("GET", "/admin/agents", VIEW_ROLES, None),
    ("GET", "/admin/approvals", VIEW_ROLES, None),
    ("POST", "/admin/agents", POLICY_ADMIN_ROLES, AGENT_BODY),
    ("PUT", "/admin/agents/{id}/permissions", POLICY_ADMIN_ROLES, {"permissions": []}),
    (
        "POST",
        "/admin/agents/{id}/quarantine",
        APPROVER_ROLES,
        {"reason": "matrix test"},
    ),
    ("POST", "/admin/agents/{id}/release", APPROVER_ROLES, {"reason": "matrix test"}),
    ("GET", "/admin/alerts", VIEW_ROLES, None),
    ("POST", "/admin/alerts/{id}/acknowledge", ANALYST_ROLES, None),
    ("POST", "/admin/approvals/{id}/decide", APPROVER_ROLES, {"decision": "approve"}),
    ("GET", "/admin/users", ORG_ADMIN_ROLES, None),
    ("PATCH", "/admin/users/{id}", ORG_ADMIN_ROLES, {"role": "viewer"}),
    ("POST", "/admin/projects", ORG_ADMIN_ROLES, PROJECT_BODY),
    ("POST", "/admin/projects/{id}/keys", POLICY_ADMIN_ROLES, {"label": "extra"}),
    (
        "PUT",
        "/admin/projects/{id}/policy",
        POLICY_ADMIN_ROLES,
        {"policy_yaml": DEFAULT_POLICY},
    ),
    ("DELETE", "/admin/keys/{id}", POLICY_ADMIN_ROLES, None),
]


@pytest.mark.parametrize(("method", "path", "allowed", "body"), MATRIX)
async def test_the_role_matrix(
    client: httpx.AsyncClient,
    role_users: dict[str, str],
    method: str,
    path: str,
    allowed: tuple[str, ...],
    body: dict[str, Any] | None,
) -> None:
    for role in ROLES:
        await sign_in(client, role)
        url = path.replace("{id}", str(uuid.uuid4()))
        response = await client.request(
            method,
            url,
            json=body,
            headers={"Idempotency-Key": f"matrix-{role}-{uuid.uuid4()}"},
        )
        label = f"{method} {path} as {role}"
        if role in allowed:
            assert response.status_code not in (401, 403), f"{label}: {response.text}"
        else:
            assert response.status_code == 403, f"{label}: {response.text}"
            assert response.json()["error"]["code"] == "forbidden_role", label


async def test_a_mutation_without_the_csrf_header_is_refused(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    del client.headers["X-CSRF-Token"]
    response = await client.post("/admin/agents", json=AGENT_BODY)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


async def test_a_wrong_csrf_header_is_refused(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    await sign_in(client, "policy_admin")
    response = await client.post(
        "/admin/agents", json=AGENT_BODY, headers={"X-CSRF-Token": "not-the-token"}
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


async def test_a_read_needs_no_csrf_header(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    await sign_in(client, "viewer")
    del client.headers["X-CSRF-Token"]
    response = await client.get("/admin/agents")
    assert response.status_code == 200


async def test_logout_needs_the_csrf_header(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    await sign_in(client, "viewer")
    del client.headers["X-CSRF-Token"]
    response = await client.post("/auth/logout")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


async def test_key_authentication_needs_no_csrf_header(
    client: httpx.AsyncClient, tenant: Tenant
) -> None:
    response = await client.post(
        "/v1/tools/consume",
        headers={"Authorization": f"Bearer {tenant.key}"},
        json={"authorization": "bogus", "tool": "crm.refund", "arguments_hash": "x"},
    )
    assert response.status_code != 403 or response.json()["error"]["code"] != "csrf_failed"


async def test_the_shared_admin_token_authenticates_nothing(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    response = await client.get("/admin/events", headers={"Authorization": f"Bearer {ADMIN_TOKEN}"})
    assert response.status_code == 401


async def _add_user(app: object, tenant: Tenant, email: str, role: str) -> uuid.UUID:
    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        user = await create_admin_user(
            session,
            project_id=tenant.project.id,
            email=email,
            password_hash=hash_password(DEMO_PASSWORD),
            role=role,
        )
        return user.id


async def _me(client: httpx.AsyncClient) -> uuid.UUID:
    response = await client.get("/auth/me")
    assert response.status_code == 200, response.text
    return uuid.UUID(response.json()["user"]["id"])


async def test_the_last_org_admin_cannot_be_demoted(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    await sign_in(client, "org_admin")
    me = await _me(client)
    response = await client.patch(f"/admin/users/{me}", json={"role": "viewer"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


async def test_the_last_org_admin_cannot_be_disabled(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    await sign_in(client, "org_admin")
    me = await _me(client)
    response = await client.patch(f"/admin/users/{me}", json={"status": "disabled"})
    assert response.status_code == 409


async def test_a_user_cannot_change_their_own_role(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
) -> None:
    await _add_user(app, tenant, "second-org-admin@demo.test", "org_admin")
    await sign_in(client, "org_admin")
    me = await _me(client)
    response = await client.patch(f"/admin/users/{me}", json={"role": "viewer"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden_role"


async def test_an_org_admin_demotes_another_org_admin(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
) -> None:
    other = await _add_user(app, tenant, "second-org-admin@demo.test", "org_admin")
    await sign_in(client, "org_admin")
    response = await client.patch(f"/admin/users/{other}", json={"role": "analyst"})
    assert response.status_code == 200, response.text
    assert response.json()["user"]["role"] == "analyst"

    listed = await client.get("/admin/users")
    assert listed.status_code == 200
    roles = {row["email"]: row["role"] for row in listed.json()["users"]}
    assert roles["second-org-admin@demo.test"] == "analyst"


async def test_a_user_in_another_project_is_not_found(
    client: httpx.AsyncClient,
    second_tenant: Tenant,
    app: object,
    role_users: dict[str, str],
) -> None:
    stranger = await _add_user(app, second_tenant, "stranger@demo.test", "viewer")
    await sign_in(client, "org_admin")
    response = await client.patch(f"/admin/users/{stranger}", json={"role": "analyst"})
    assert response.status_code == 404


async def test_an_unknown_role_or_status_is_refused(
    client: httpx.AsyncClient,
    tenant: Tenant,
    app: object,
    role_users: dict[str, str],
) -> None:
    viewer_id = await _add_user(app, tenant, "plain@demo.test", "viewer")
    await sign_in(client, "org_admin")
    unknown_role = await client.patch(f"/admin/users/{viewer_id}", json={"role": "root"})
    assert unknown_role.status_code == 400
    unknown_status = await client.patch(f"/admin/users/{viewer_id}", json={"status": "gone"})
    assert unknown_status.status_code == 400
    empty = await client.patch(f"/admin/users/{viewer_id}", json={})
    assert empty.status_code == 400
