"""Alert webhook: delivery, retry and redaction."""

from __future__ import annotations

import httpx
import respx

from custos.core.alerts import raise_alert
from custos.core.webhooks import redact
from tests.conftest import Tenant, sign_in

WEBHOOK = "https://hooks.test/custos"


def test_redact_masks_sensitive_keys_at_any_depth() -> None:
    cleaned = redact(
        {
            "type": "agent_quarantined",
            "token": "sk-secret",
            "nested": {"password": "hunter2", "api_key": "pw_live_x"},
            "items": [{"authorization": "Bearer abc"}],
        }
    )
    assert cleaned["type"] == "agent_quarantined"
    assert cleaned["token"] == "[REDACTED]"
    assert cleaned["nested"]["password"] == "[REDACTED]"
    assert cleaned["nested"]["api_key"] == "[REDACTED]"
    assert cleaned["items"][0]["authorization"] == "[REDACTED]"


async def _seed_alert(app: object, tenant: Tenant) -> None:
    db = app.state.db  # type: ignore[attr-defined]
    async with db.session() as session:
        await raise_alert(
            session,
            project_id=tenant.project.id,
            severity="high",
            alert_type="agent_quarantined",
        )
        await session.commit()


async def test_a_pending_alert_is_delivered(
    client: httpx.AsyncClient, app: object, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await _seed_alert(app, tenant)
    settings = app.state.settings  # type: ignore[attr-defined]
    settings.alert_webhook_url = WEBHOOK
    settings.alert_webhook_retry_seconds = 0

    with respx.mock:
        route = respx.post(WEBHOOK).mock(return_value=httpx.Response(200))
        await sign_in(client, "analyst")
        response = await client.post("/admin/alerts/dispatch")
    assert response.status_code == 200, response.text
    assert response.json()["delivered"] == 1
    assert response.json()["failed"] == 0
    assert route.called
    sent = route.calls[0].request
    assert b"agent_quarantined" in sent.content
    assert b"sk-" not in sent.content

    alerts = await client.get("/admin/alerts")
    assert alerts.json()["alerts"][0]["id"]


async def test_three_failures_mark_the_alert_failed(
    client: httpx.AsyncClient, app: object, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await _seed_alert(app, tenant)
    settings = app.state.settings  # type: ignore[attr-defined]
    settings.alert_webhook_url = WEBHOOK
    settings.alert_webhook_retry_seconds = 0
    settings.alert_webhook_max_attempts = 3

    with respx.mock:
        route = respx.post(WEBHOOK).mock(return_value=httpx.Response(500))
        await sign_in(client, "analyst")
        response = await client.post("/admin/alerts/dispatch")
    assert response.status_code == 200, response.text
    assert response.json()["delivered"] == 0
    assert response.json()["failed"] == 1
    assert route.call_count == 3


async def test_no_webhook_url_sends_nothing(
    client: httpx.AsyncClient, app: object, tenant: Tenant, role_users: dict[str, str]
) -> None:
    await _seed_alert(app, tenant)
    settings = app.state.settings  # type: ignore[attr-defined]
    settings.alert_webhook_url = None

    await sign_in(client, "analyst")
    response = await client.post("/admin/alerts/dispatch")
    assert response.status_code == 200
    assert response.json()["skipped"] == 1
