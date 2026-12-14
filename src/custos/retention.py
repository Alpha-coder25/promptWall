"""Retention: remove proxy requests older than each project's `retention_days`.

Run it as a command:

    python -m custos.retention --dry-run
    python -m custos.retention --apply

The default is a dry run. It prints the counts and deletes nothing. `--apply`
deletes request rows and their messages and detections. Gate decisions, approvals,
authorizations and alerts are kept: they are audit rows, not proxy content.

`--days N` overrides every project's setting for one run. Use it only with a clear
reason; the project setting is the normal source.
"""

from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from custos.core.config import load_settings
from custos.storage.db import Database
from custos.storage.models import Detection, Project, RequestMessage, RequestRecord


@dataclass(frozen=True)
class ProjectReport:
    project_id: str
    name: str
    retention_days: int
    matched: int
    deleted: int


async def purge_requests(
    session: AsyncSession,
    *,
    apply: bool = False,
    days: int | None = None,
    now: datetime | None = None,
) -> list[ProjectReport]:
    """Count, and optionally delete, proxy requests past their retention window."""
    moment = now or datetime.now(UTC)
    projects = list((await session.execute(select(Project))).scalars().all())
    reports: list[ProjectReport] = []
    for project in projects:
        retention = days if days is not None else project.retention_days
        cutoff = moment - timedelta(days=retention)
        stale = list(
            (
                await session.execute(
                    select(RequestRecord.id).where(
                        RequestRecord.project_id == project.id,
                        RequestRecord.created_at < cutoff,
                    )
                )
            )
            .scalars()
            .all()
        )
        deleted = 0
        if apply and stale:
            for table in (RequestMessage, Detection):
                await session.execute(delete(table).where(table.request_id.in_(stale)))
            result = await session.execute(
                delete(RequestRecord).where(
                    RequestRecord.project_id == project.id,
                    RequestRecord.id.in_(stale),
                )
            )
            deleted = int(getattr(result, "rowcount", 0) or 0)
            await session.flush()
        reports.append(
            ProjectReport(
                project_id=str(project.id),
                name=project.name,
                retention_days=retention,
                matched=len(stale),
                deleted=deleted,
            )
        )
    return reports


async def _run(*, apply: bool, days: int | None) -> int:
    settings = load_settings()
    db = Database(settings.database_url)
    try:
        try:
            async with db.session() as session:
                reports = await purge_requests(session, apply=apply, days=days)
                await session.commit()
        except OperationalError:
            print("The database has no Custos tables. Run the migrations first.")
            return 1
    finally:
        await db.close()
    total = sum(item.matched for item in reports)
    removed = sum(item.deleted for item in reports)
    mode = "apply" if apply else "dry-run"
    print(f"Retention {mode}: {len(reports)} project(s), {total} request(s) past the window.")
    for item in reports:
        print(
            f"  {item.name}: retention={item.retention_days}d "
            f"matched={item.matched} deleted={item.deleted}"
        )
    print(f"Rows deleted: {removed}.")
    if not apply:
        print("Dry run: nothing was deleted. Add --apply to delete.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Delete proxy requests past retention.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--dry-run", action="store_true", help="count only (default)")
    group.add_argument("--apply", action="store_true", help="delete the matched rows")
    parser.add_argument(
        "--days",
        type=int,
        default=None,
        help="override every project's retention_days for this run",
    )
    args = parser.parse_args(argv)
    if args.days is not None and args.days < 0:
        parser.error("--days must be zero or more")
    return asyncio.run(_run(apply=bool(args.apply), days=args.days))


__all__: list[Any] = ["ProjectReport", "main", "purge_requests"]

if __name__ == "__main__":
    raise SystemExit(main())
