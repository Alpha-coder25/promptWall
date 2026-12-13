"""Day 9: Argon2id passwords, the bootstrap command and the legacy token.

Done when: bootstrap creates one Org Admin and refuses a second run, and the legacy
token is rejected outside `ENV=dev`.
"""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
from pydantic import SecretStr
from sqlalchemy import select

from custos.bootstrap import BootstrapError, bootstrap
from custos.core.authn import (
    hash_password,
    hash_password_pbkdf2,
    password_needs_rehash,
    verify_password,
)
from custos.core.config import Settings
from custos.main import create_app
from custos.storage.db import Database
from custos.storage.models import AdminUser
from custos.storage.repositories import create_admin_user
from tests.conftest import ADMIN_TOKEN, Tenant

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


def _settings(tmp_path: Path, *, env: str, allow_legacy: bool, name: str) -> Settings:
    return Settings(
        database_url=_database_url(tmp_path, name),
        upstream_base_url="https://upstream.test/v1",
        upstream_api_key=SecretStr("sk-test"),
        admin_token=SecretStr(ADMIN_TOKEN),
        log_level="CRITICAL",
        env=env,
        allow_legacy_admin_token=allow_legacy,
        auto_create_schema=False,
    )


async def _admin_status(settings: Settings) -> int:
    application = create_app(settings)
    db = Database(settings.database_url)
    await db.create_schema()
    application.state.settings = settings
    application.state.db = db
    try:
        transport = httpx.ASGITransport(app=application)
        async with httpx.AsyncClient(transport=transport, base_url="http://gateway.test") as http:
            response = await http.get(
                "/admin/events", headers={"Authorization": f"Bearer {ADMIN_TOKEN}"}
            )
        return response.status_code
    finally:
        await db.close()


async def test_the_legacy_token_is_off_by_default(tmp_path: Path) -> None:
    settings = _settings(tmp_path, env="dev", allow_legacy=False, name="off.db")
    assert await _admin_status(settings) == 401


async def test_the_legacy_token_is_rejected_outside_dev(tmp_path: Path) -> None:
    settings = _settings(tmp_path, env="prod", allow_legacy=True, name="prod.db")
    assert settings.legacy_admin_token_enabled is False
    assert await _admin_status(settings) == 401


async def test_the_legacy_token_works_in_dev_when_enabled(tmp_path: Path) -> None:
    settings = _settings(tmp_path, env="dev", allow_legacy=True, name="on.db")
    assert settings.legacy_admin_token_enabled is True
    assert await _admin_status(settings) == 200
