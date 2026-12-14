"""Retention: count and delete proxy requests past the project window."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from custos.retention import purge_requests
from custos.storage.models import RequestRecord
from tests.conftest import Tenant


def _request(project_id: uuid.UUID, *, created_at: datetime) -> RequestRecord:
    return RequestRecord(
        id=uuid.uuid4(),
        project_id=project_id,
        decision="allow",
        inspection_status="inspected",
        content_hash="a" * 64,
        latency_ms=1,
        created_at=created_at,
    )


async def test_a_dry_run_counts_and_deletes_nothing(app: object, tenant: Tenant) -> None:
    db = app.state.db  # type: ignore[attr-defined]
    old = _request(tenant.project.id, created_at=datetime.now(UTC) - timedelta(days=60))
    fresh = _request(tenant.project.id, created_at=datetime.now(UTC))
    async with db.session() as session:
        session.add_all([old, fresh])
        await session.commit()

    async with db.session() as session:
        reports = await purge_requests(session, apply=False)
        await session.commit()
    project = next(item for item in reports if item.project_id == str(tenant.project.id))
    assert project.matched == 1
    assert project.deleted == 0

    async with db.session() as session:
        rows = list((await session.execute(RequestRecord.__table__.select())).all())
    assert len(rows) == 2


async def test_apply_deletes_only_the_old_request(app: object, tenant: Tenant) -> None:
    db = app.state.db  # type: ignore[attr-defined]
    old = _request(tenant.project.id, created_at=datetime.now(UTC) - timedelta(days=60))
    fresh = _request(tenant.project.id, created_at=datetime.now(UTC))
    async with db.session() as session:
        session.add_all([old, fresh])
        await session.commit()

    async with db.session() as session:
        reports = await purge_requests(session, apply=True)
        await session.commit()
    project = next(item for item in reports if item.project_id == str(tenant.project.id))
    assert project.deleted == 1

    async with db.session() as session:
        remaining = list((await session.execute(RequestRecord.__table__.select())).all())
    assert [row.id for row in remaining] == [fresh.id]


async def test_the_days_override_applies_to_every_project(
    app: object, tenant: Tenant
) -> None:
    db = app.state.db  # type: ignore[attr-defined]
    recent = _request(tenant.project.id, created_at=datetime.now(UTC) - timedelta(days=10))
    async with db.session() as session:
        session.add(recent)
        await session.commit()

    async with db.session() as session:
        reports = await purge_requests(session, apply=True, days=5)
        await session.commit()
    project = next(item for item in reports if item.project_id == str(tenant.project.id))
    assert project.retention_days == 5
    assert project.deleted == 1
