"""Day 9: Argon2id passwords and the bootstrap command.

Done when: bootstrap creates one Org Admin and refuses a second run. The shared
`ADMIN_TOKEN` no longer authenticates any route; `tests/security/test_rbac.py`
checks that.
"""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
from sqlalchemy import select

from custos.bootstrap import BootstrapError, bootstrap
from custos.core.authn import (
    hash_password,
    hash_password_pbkdf2,
    password_needs_rehash,
    verify_password,
)
from custos.storage.db import Database
from custos.storage.models import AdminUser
from custos.storage.repositories import create_admin_user
from tests.conftest import Tenant

PASSWORD = "first-admin-password"


def _database_url(tmp_path: Path, name: str = "bootstrap.db") -> str:
    return f"sqlite+aiosqlite:///{(tmp_path / name).as_posix()}"


async def _migrated(tmp_path: Path) -> str:
    """Bootstrap runs after migrations, so the tables must exist first."""
    url = _database_url(tmp_path)
    db = Database(url)
    try:
        await db.create_schema()
    finally:
        await db.close()
    return url


def test_hash_password_uses_argon2id() -> None:
    stored = hash_password(PASSWORD)
    assert stored.startswith("$argon2id$")
    assert verify_password(PASSWORD, stored) is True
    assert verify_password("wrong-password", stored) is False


def test_a_legacy_pbkdf2_hash_still_verifies_and_wants_a_rehash() -> None:
    legacy = hash_password_pbkdf2(PASSWORD)
    assert legacy.startswith("pbkdf2_sha256$")
    assert verify_password(PASSWORD, legacy) is True
    assert password_needs_rehash(legacy) is True
    assert password_needs_rehash(hash_password(PASSWORD)) is False
    assert password_needs_rehash(None) is True


async def test_bootstrap_creates_one_org_admin(tmp_path: Path) -> None:
    url = await _migrated(tmp_path)
    result = await bootstrap(url, email=" Owner@Example.test ", password=PASSWORD)

    db = Database(url)
    try:
        async with db.session() as session:
            users = (await session.execute(select(AdminUser))).scalars().all()
    finally:
        await db.close()

    assert len(users) == 1
    user = users[0]
    assert user.email == "owner@example.test"
    assert user.role == "org_admin"
    assert user.status == "active"
    assert str(user.project_id) == result.project_id
    assert user.password_hash is not None
    assert user.password_hash.startswith("$argon2id$")
    assert verify_password(PASSWORD, user.password_hash) is True
    assert result.project_api_key.startswith("pw_live_")


async def test_bootstrap_refuses_a_second_run(tmp_path: Path) -> None:
    url = await _migrated(tmp_path)
    await bootstrap(url, email="owner@example.test", password=PASSWORD)

    with pytest.raises(BootstrapError, match="already exists"):
        await bootstrap(url, email="other@example.test", password=PASSWORD)

    db = Database(url)
    try:
        async with db.session() as session:
            users = (await session.execute(select(AdminUser))).scalars().all()
    finally:
        await db.close()
    assert len(users) == 1


async def test_bootstrap_refuses_a_short_password(tmp_path: Path) -> None:
    with pytest.raises(BootstrapError, match="at least 12"):
        await bootstrap(_database_url(tmp_path), email="owner@example.test", password="short")


async def test_login_replaces_a_legacy_hash(
    client: httpx.AsyncClient, app: object, tenant: Tenant
) -> None:
    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        user = await create_admin_user(
            session,
            project_id=tenant.project.id,
            email="legacy@demo.test",
            password_hash=hash_password_pbkdf2(PASSWORD),
            role="analyst",
        )
        user_id = user.id

    response = await client.post(
        "/auth/login", json={"email": "legacy@demo.test", "password": PASSWORD}
    )
    assert response.status_code == 200, response.text

    async with db.session() as session:
        row = await session.get(AdminUser, user_id)
    assert row is not None
    assert row.password_hash is not None
    assert row.password_hash.startswith("$argon2id$")
