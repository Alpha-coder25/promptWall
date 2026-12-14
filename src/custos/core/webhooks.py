"""Alert webhook delivery with retry and redaction.

An alert row starts as `pending`. `deliver_pending` sends it to the configured
webhook, retries a failed send, and records the attempt. After the last attempt the
row becomes `failed`. When no webhook URL is set, nothing is sent and the row stays
`pending`.

The payload carries identifiers and labels only: no message text, no arguments and no
secrets. `redact` is a second guard for accidental fields.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any, cast

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from custos.core.config import Settings
from custos.storage.models import Alert
from custos.storage.repositories import list_pending_alerts
from custos.telemetry.logging import get_logger

logger = get_logger("custos.webhooks")

SENSITIVE_KEYS = ("token", "secret", "password", "api_key", "authorization", "credential")


def redact(value: Any) -> Any:
    """Mask a value whose key looks sensitive, at any depth."""
    if isinstance(value, dict):
        cleaned: dict[str, Any] = {}
        for key, item in value.items():
            lowered = str(key).lower()
            if any(marker in lowered for marker in SENSITIVE_KEYS):
                cleaned[key] = "[REDACTED]"
            else:
                cleaned[key] = redact(item)
        return cleaned
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def alert_payload(alert: Alert) -> dict[str, Any]:
    """The webhook body. It never carries raw content."""
    return cast(
        dict[str, Any],
        redact(
            {
                "event": "custos.alert",
                "id": str(alert.id),
                "project_id": str(alert.project_id),
                "severity": alert.severity,
                "type": alert.type,
                "ref_type": alert.ref_type,
                "ref_id": str(alert.ref_id) if alert.ref_id else None,
                "status": alert.status,
                "created_at": alert.created_at.isoformat(),
            }
        ),
    )


async def deliver_alert(
    alert: Alert,
    settings: Settings,
    *,
    client: httpx.AsyncClient | None = None,
) -> bool:
    """Send one alert. Return True on a 2xx answer. Update the row in place."""
    assert settings.alert_webhook_url is not None
    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=settings.alert_webhook_timeout_seconds)
    delivered = False
    last_error: str | None = None
    try:
        for attempt in range(settings.alert_webhook_max_attempts):
            alert.delivery_attempts += 1
            try:
                response = await http.post(settings.alert_webhook_url, json=alert_payload(alert))
                if 200 <= response.status_code < 300:
                    delivered = True
                    break
                last_error = f"webhook answered {response.status_code}"
            except httpx.HTTPError as exc:
                last_error = f"webhook transport error: {type(exc).__name__}"
            if attempt + 1 < settings.alert_webhook_max_attempts:
                await asyncio.sleep(settings.alert_webhook_retry_seconds)
    finally:
        if owns_client:
            await http.aclose()

    if delivered:
        alert.delivery_status = "delivered"
        alert.delivered_at = datetime.now(UTC)
        alert.last_error = None
    else:
        alert.last_error = (last_error or "unknown webhook error")[:300]
        if alert.delivery_attempts >= settings.alert_webhook_max_attempts:
            alert.delivery_status = "failed"
    return delivered


async def deliver_pending(
    session: AsyncSession,
    settings: Settings,
    *,
    project_id: uuid.UUID | None = None,
    limit: int = 20,
) -> dict[str, int]:
    """Try every pending alert. The caller commits the session."""
    if settings.alert_webhook_url is None:
        return {"delivered": 0, "failed": 0, "pending": 0, "skipped": 1}
    alerts = await list_pending_alerts(session, project_id=project_id, limit=limit)
    delivered = 0
    failed = 0
    async with httpx.AsyncClient(timeout=settings.alert_webhook_timeout_seconds) as client:
        for alert in alerts:
            if await deliver_alert(alert, settings, client=client):
                delivered += 1
            elif alert.delivery_status == "failed":
                failed += 1
    await session.flush()
    logger.info(
        "alert_dispatch_done",
        delivered=delivered,
        failed=failed,
        project_id=str(project_id) if project_id else None,
    )
    return {
        "delivered": delivered,
        "failed": failed,
        "pending": len(alerts) - delivered - failed,
        "skipped": 0,
    }


__all__ = ["alert_payload", "deliver_alert", "deliver_pending", "redact"]
