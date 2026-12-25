"""Seed the local live demo: three role users, four agents and their grants.

Run after `alembic upgrade head` and `custos.bootstrap`:

    python demo/seed_live.py

It uses the database in `.env`. It prints the demo sign-in details, and writes the
agent keys to `demo/.demo-keys.json` (gitignored). Re-running adds new agents with the
same names, so reset the database first for a clean demo.
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import cast

from sqlalchemy import select

from custos.core.authn import hash_password
from custos.core.config import load_settings
from custos.storage.db import Database
from custos.storage.models import Project
from custos.storage.repositories import (
    create_admin_user,
    create_agent,
    get_admin_user_by_email,
    get_agent_by_name,
    list_agent_permissions,
    replace_agent_permissions,
)

DEMO_PASSWORD = "custos-demo-password"
ROLE_USERS = {
    "policy@demo.test": "policy_admin",
    "approver@demo.test": "approver",
    "analyst@demo.test": "analyst",
}
AGENTS = {
    "intake-bot": [{"tool_name": "crm.read_ticket", "action": "read", "data_scope": ["customer"]}],
    "refund-bot": [
        {"tool_name": "crm.issue_refund", "action": "execute", "data_scope": ["customer"]}
    ],
    "mail-bot": [{"tool_name": "mail.send", "action": "execute", "data_scope": ["customer"]}],
}


async def seed() -> dict[str, str]:
    settings = load_settings()
    db = Database(settings.database_url)
    keys: dict[str, str] = {}
    try:
        async with db.session() as session:
            project = (
                await session.execute(select(Project).order_by(Project.created_at))
            ).scalars().first()
            if project is None:
                raise SystemExit("No project. Run custos.bootstrap first.")

            for email, role in ROLE_USERS.items():
                if await get_admin_user_by_email(session, email) is None:
                    await create_admin_user(
                        session,
                        project_id=project.id,
                        email=email,
                        password_hash=hash_password(DEMO_PASSWORD),
                        role=role,
                    )

            admin_id = None
            for name, permissions in AGENTS.items():
                agent = await get_agent_by_name(
                    session, project_id=project.id, name=name
                )
                if agent is None:
                    agent, raw_key = await create_agent(
                        session,
                        project_id=project.id,
                        name=name,
                        owner="Support Desk",
                        environment="production",
                    )
                else:
                    raw_key = ""
                keys[name] = raw_key
                if not await list_agent_permissions(
                    session, project_id=project.id, agent_id=agent.id
                ):
                    await replace_agent_permissions(
                        session,
                        project_id=project.id,
                        agent_id=agent.id,
                        permissions=cast(list[dict[str, object]], permissions),
                        created_by=admin_id,
                    )
    finally:
        await db.close()

    out = Path(__file__).with_name(".demo-keys.json")
    existing: dict[str, str] = {}
    if out.exists():
        existing = json.loads(out.read_text(encoding="utf-8"))
    for name, key in keys.items():
        if key:
            existing[name] = key
    out.write_text(json.dumps(existing, indent=2), encoding="utf-8")
    os.chmod(out, 0o600)
    print(f"Seeded project and {len(AGENTS)} agents. Keys: {out}")
    for email, role in ROLE_USERS.items():
        print(f"  {email} ({role}) password {DEMO_PASSWORD}")
    return existing


if __name__ == "__main__":
    asyncio.run(seed())
