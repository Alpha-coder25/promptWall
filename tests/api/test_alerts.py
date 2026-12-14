"""Day 11: list and acknowledge alerts.

Alerts are project-scoped. A Viewer may list them; an Analyst or higher may
acknowledge. Duplicate alerts in one five-minute window collapse into one row.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import httpx
from sqlalchemy import select

from custos.core.alerts import raise_alert
from custos.core.authn import hash_password
from custos.storage.models import Alert
from custos.storage.repositories import create_admin_user
from tests.conftest import (
    DEMO_PASSWORD,
    Tenant,
    sign_in,
)


async def _seed_alert(app: object, tenant: Tenant, *, severity: str = "high") -> uuid.UUID:
    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        alert = await raise_alert(
            session,
            project_id=tenant.project.id,
            severity=severity,
            alert_type="agent_quarantined",
            ref_type="agent",
            ref_id=uuid.uuid4(),
        )
        await session.commit()
        return alert.id


async def test_a_viewer_lists_alerts(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str], app: object
) -> None:
    alert_id = await _seed_alert(app, tenant)

    await sign_in(client, "viewer")
    response = await client.get("/admin/alerts")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["next_cursor"] is None
    assert len(body["alerts"]) == 1
    assert body["alerts"][0]["id"] == str(alert_id)
    assert body["alerts"][0]["status"] == "open"
    assert body["alerts"][0]["dedupe_key"].startswith("agent_quarantined:")


async def test_alert_filters(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str], app: object
) -> None:
    await _seed_alert(app, tenant, severity="low")
    await _seed_alert(app, tenant, severity="critical")

    await sign_in(client, "viewer")
    filtered = await client.get("/admin/alerts", params={"severity": "critical"})
    assert filtered.status_code == 200
    assert [item["severity"] for item in filtered.json()["alerts"]] == ["critical"]

    nothing = await client.get("/admin/alerts", params={"status": "acknowledged"})
    assert nothing.status_code == 200
    assert nothing.json()["alerts"] == []


async def test_analyst_acknowledges_and_a_viewer_cannot(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str], app: object
) -> None:
    alert_id = await _seed_alert(app, tenant)

    await sign_in(client, "viewer")
    forbidden = await client.post(f"/admin/alerts/{alert_id}/acknowledge")
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "forbidden_role"

    await sign_in(client, "analyst")
    first = await client.post(f"/admin/alerts/{alert_id}/acknowledge")
    assert first.status_code == 200, first.text
    alert = first.json()["alert"]
    assert alert["status"] == "acknowledged"
    assert alert["acknowledged_by"] is not None
    assert alert["acknowledged_at"] is not None

    repeat = await client.post(f"/admin/alerts/{alert_id}/acknowledge")
    assert repeat.status_code == 200
    assert repeat.json()["alert"]["acknowledged_at"] == alert["acknowledged_at"]


async def test_duplicate_alerts_in_one_window_collapse(
    client: httpx.AsyncClient, tenant: Tenant, role_users: dict[str, str], app: object
) -> None:
    db = app.state.db  # type: ignore[attr-defined]
    moment = datetime(2026, 12, 14, 10, 1, tzinfo=UTC)
    async with db.session() as session:
        first = await raise_alert(
            session,
            project_id=tenant.project.id,
            severity="high",
            alert_type="agent_quarantined",
            ref_type="agent",
            ref_id=uuid.uuid4(),
            dedupe_key="same-event",
            now=moment,
        )
        second = await raise_alert(
            session,
            project_id=tenant.project.id,
            severity="high",
            alert_type="agent_quarantined",
            ref_type="agent",
            ref_id=uuid.uuid4(),
            dedupe_key="same-event",
            now=moment.replace(minute=4),
        )
        await session.commit()
    assert first.id == second.id

    async with db.session() as session:
        rows = list((await session.execute(select(Alert))).scalars().all())
    assert len(rows) == 1


async def test_another_project_cannot_read_or_acknowledge_the_alert(
    client: httpx.AsyncClient,
    tenant: Tenant,
    second_tenant: Tenant,
    role_users: dict[str, str],
    app: object,
) -> None:
    alert_id = await _seed_alert(app, tenant)

    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        await create_admin_user(
            session,
            project_id=second_tenant.project.id,
            email="other-analyst@demo.test",
            password_hash=hash_password(DEMO_PASSWORD),
            role="analyst",
        )

    login = await client.post(
        "/auth/login",
        json={"email": "other-analyst@demo.test", "password": DEMO_PASSWORD},
    )
    assert login.status_code == 200, login.text
    client.headers["X-CSRF-Token"] = login.json()["csrf_token"]

    listed = await client.get("/admin/alerts")
    assert listed.status_code == 200
    assert all(item["id"] != str(alert_id) for item in listed.json()["alerts"])

    acknowledge = await client.post(f"/admin/alerts/{alert_id}/acknowledge")
    assert acknowledge.status_code == 404
