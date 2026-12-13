"""Seed demo users and agents for local development.

Run after migrations:

    python -m custos.seed [--database-url URL] [--password PASSWORD]

It creates one project named `demo`, one active user per role and two agents. Every
demo user shares the same password. The output prints the emails and the agent keys,
which are shown once. Do not run this against a production database.
"""

from __future__ import annotations

import argparse
import asyncio
import os
from dataclasses import dataclass
from pathlib import Path

from custos.core.authn import hash_password
from custos.core.policy import load_default_policy_text
from custos.storage.db import Database
from custos.storage.repositories import (
    create_admin_user,
    create_agent,
    create_project,
    get_admin_user_by_email,
    get_agent_by_name,
)

DEMO_PASSWORD = "custos-demo-1234"
DEMO_PROJECT = "demo"

# One user per role. The Approver is separate because an Org Admin cannot approve.
DEMO_USERS: tuple[tuple[str, str], ...] = (
    ("viewer", "viewer@demo.test"),
    ("analyst", "analyst@demo.test"),
    ("approver", "approver@demo.test"),
    ("policy_admin", "policy-admin@demo.test"),
    ("org_admin", "org-admin@demo.test"),
)

DEMO_AGENTS: tuple[tuple[str, str, str], ...] = (
    ("refund-bot", "Customer Operations", "production"),
    ("qa-bot", "Quality Assurance", "staging"),
)


@dataclass
class SeedResult:
    project_id: str
    project_api_key: str
    users: list[str]
    agents: dict[str, str]


async def seed_demo(database_url: str, *, password: str = DEMO_PASSWORD) -> SeedResult:
    db = Database(database_url)
    try:
        default_policy = load_default_policy_text(_config_dir() / "default_policy.yaml")
        async with db.session() as session:
            project, raw_key, _policy = await create_project(
                session,
                name=DEMO_PROJECT,
                mode="balanced",
                fail_mode="closed",
                pinned_system_prompt_hash=None,
                store_raw_text=False,
                retention_days=30,
                policy_yaml=default_policy,
            )

            created: list[str] = []
            for role, email in DEMO_USERS:
                if await get_admin_user_by_email(session, email) is not None:
                    continue
                await create_admin_user(
                    session,
                    project_id=project.id,
                    email=email,
                    password_hash=hash_password(password),
                    role=role,
                )
                created.append(email)

            agents: dict[str, str] = {}
            for name, owner, environment in DEMO_AGENTS:
                if await get_agent_by_name(session, project_id=project.id, name=name):
                    continue
                _agent, agent_key = await create_agent(
                    session,
                    project_id=project.id,
                    name=name,
                    owner=owner,
                    environment=environment,
                )
                agents[name] = agent_key

            return SeedResult(
                project_id=str(project.id),
                project_api_key=raw_key,
                users=created,
                agents=agents,
            )
    finally:
        await db.close()


def _config_dir() -> Path:
    env = os.environ.get("CONFIG_DIR")
    if env:
        return Path(env)
    repo_root = Path(__file__).resolve().parents[2]
    if (repo_root / "configs").is_dir():
        return repo_root / "configs"
    return Path("configs")


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Custos demo data.")
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL"),
        help="Defaults to $DATABASE_URL.",
    )
    parser.add_argument("--password", default=DEMO_PASSWORD, help="Password for every demo user.")
    args = parser.parse_args()
    if not args.database_url:
        raise SystemExit("Set DATABASE_URL or pass --database-url.")

    result = asyncio.run(seed_demo(args.database_url, password=args.password))
    print(f"project: {result.project_id}")
    print(f"project api key: {result.project_api_key}")
    print(f"password for every demo user: {args.password}")
    for email in result.users:
        print(f"user: {email}")
    for name, key in result.agents.items():
        print(f"agent {name}: {key}")


if __name__ == "__main__":
    main()
