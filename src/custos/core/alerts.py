"""Alerts raised by the gate, approvals and agent quarantine.

One alert per `(project_id, dedupe_key, dedupe_bucket)`. The bucket is a five-minute
label, so a repeated event in the same window returns the first row instead of a new
one. The functions here do not commit; the caller commits its own transaction.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from custos.storage.models import Alert
from custos.storage.repositories import find_alert, get_alert

DEDUPE_WINDOW_MINUTES = 5


def dedupe_bucket(now: datetime | None = None) -> str:
    """Portable window label, for example `2026-12-14T10:15`."""
    moment = now or datetime.now(UTC)
    floored = (moment.minute // DEDUPE_WINDOW_MINUTES) * DEDUPE_WINDOW_MINUTES
    return moment.replace(minute=floored, second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M")


def default_dedupe_key(
    alert_type: str, ref_type: str | None = None, ref_id: uuid.UUID | None = None
) -> str:
    return f"{alert_type}:{ref_type or '-'}:{ref_id or '-'}"


async def raise_alert(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    severity: str,
    alert_type: str,
    ref_type: str | None = None,
    ref_id: uuid.UUID | None = None,
    dedupe_key: str | None = None,
    now: datetime | None = None,
) -> Alert:
    """Add one open alert, or return the alert already in this window.

    A duplicate race is absorbed by a savepoint, so the caller's transaction stays
    usable and its other writes are not rolled back.
    """
    key = dedupe_key or default_dedupe_key(alert_type, ref_type, ref_id)
    bucket = dedupe_bucket(now)
    existing = await find_alert(
        session, project_id=project_id, dedupe_key=key, dedupe_bucket=bucket
    )
    if existing is not None:
        return existing

    alert = Alert(
        project_id=project_id,
        severity=severity,
        type=alert_type,
        ref_type=ref_type,
        ref_id=ref_id,
        dedupe_key=key,
        dedupe_bucket=bucket,
        status="open",
    )
    try:
        async with session.begin_nested():
            session.add(alert)
            await session.flush()
    except IntegrityError:
        existing = await find_alert(
            session, project_id=project_id, dedupe_key=key, dedupe_bucket=bucket
        )
        if existing is None:
            raise
        return existing
    return alert


async def acknowledge_alert(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    alert_id: uuid.UUID,
    user_id: uuid.UUID,
    now: datetime | None = None,
) -> Alert | None:
    """Mark an open alert acknowledged. A repeat keeps the first acknowledgement."""
    alert = await get_alert(session, project_id=project_id, alert_id=alert_id)
    if alert is None:
        return None
    if alert.status == "open":
        alert.status = "acknowledged"
        alert.acknowledged_by = user_id
        alert.acknowledged_at = now or datetime.now(UTC)
        await session.flush()
    return alert
