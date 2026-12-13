"""Day 3 login stub: every role can sign in, bad credentials are generic."""

from __future__ import annotations

import httpx
import pytest

from custos.core.authn import hash_password
from custos.storage.repositories import create_admin_user
from tests.conftest import DEMO_PASSWORD, ROLE_EMAILS, Tenant


async def login(
    client: httpx.AsyncClient, email: str, password: str = DEMO_PASSWORD
) -> httpx.Response:
    return await client.post("/auth/login", json={"email": email, "password": password})


@pytest.mark.parametrize("role", list(ROLE_EMAILS))
async def test_each_role_can_sign_in(
    client: httpx.AsyncClient, role_users: dict[str, str], role: str
) -> None:
    response = await login(client, ROLE_EMAILS[role])
    assert response.status_code == 200
    body = response.json()
    assert body["user"]["role"] == role
    assert body["user"]["status"] == "active"
    assert body["csrf_token"]
    assert "custos_session" in client.cookies

    me = await client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["role"] == role


async def test_bad_password_is_generic(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    response = await login(client, ROLE_EMAILS["viewer"], password="wrong-password")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_api_key"


async def test_unknown_email_is_indistinguishable(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    response = await login(client, "nobody@demo.test", password=DEMO_PASSWORD)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_api_key"


async def test_disabled_account_cannot_sign_in(
    client: httpx.AsyncClient, tenant: Tenant, app: object
) -> None:
    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        await create_admin_user(
            session,
            project_id=tenant.project.id,
            email="disabled@demo.test",
            password_hash=hash_password(DEMO_PASSWORD),
            role="viewer",
            status="disabled",
        )

    response = await login(client, "disabled@demo.test")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden_role"


async def test_logout_clears_the_session(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    signed_in = await login(client, ROLE_EMAILS["viewer"])
    assert signed_in.status_code == 200
    logout = await client.post(
        "/auth/logout",
        headers={"X-CSRF-Token": signed_in.json()["csrf_token"]},
    )
    assert logout.status_code == 200
    assert logout.json() == {"ok": True}
    assert (await client.get("/auth/me")).status_code == 401


async def test_tampered_cookie_is_rejected(
    client: httpx.AsyncClient, role_users: dict[str, str]
) -> None:
    assert (await login(client, ROLE_EMAILS["viewer"])).status_code == 200
    client.cookies.set("custos_session", "v1.not-a-real-token.not-a-real-signature")
    assert (await client.get("/auth/me")).status_code == 401


async def test_me_requires_a_session(client: httpx.AsyncClient) -> None:
    response = await client.get("/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_api_key"
