"""Create the first project and the first Org Admin.

Run once, after migrations:

    python -m custos.bootstrap --email you@example.com

The command refuses to run when an active user exists, so it cannot be used to add a
second Org Admin. Set the password with `--password`, with `CUSTOS_BOOTSTRAP_PASSWORD`,
or at the prompt. The project key is printed once.

Separation of duties: the bootstrap command is the only path that creates the first Org
Admin. Later users come from the user API, and an Org Admin can never approve an
exception.
"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import os
from dataclasses import dataclass
from pathlib import Path

from custos.core.authn import hash_password
from custos.core.policy import load_default_policy_text
from custos.storage.db import Database
from custos.storage.repositories import (
    count_active_users,
    create_admin_user,
    create_project,
    get_admin_user_by_email,
)

DEFAULT_PROJECT = "custos"
MIN_PASSWORD_LENGTH = 12


class BootstrapError(RuntimeError):
    """The database is not in a state where bootstrap may run."""


@dataclass
class BootstrapResult:
    project_id: str
    project_api_key: str
    email: str


async def bootstrap(
    database_url: str,
    *,
    email: str,
    password: str,
    project_name: str = DEFAULT_PROJECT,
) -> BootstrapResult:
    """Create one project and one active Org Admin. Refuse if anyone is active."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise BootstrapError(f"The password must have at least {MIN_PASSWORD_LENGTH} characters.")
    normalized = email.strip().lower()

    db = Database(database_url)
    try:
        async with db.session() as session:
            if await count_active_users(session) > 0:
                raise BootstrapError("An active user already exists. Bootstrap may run only once.")
            if await get_admin_user_by_email(session, normalized) is not None:
                raise BootstrapError("That email already has a row in the database.")

            policy_yaml = load_default_policy_text(_config_dir() / "default_policy.yaml")
            project, raw_key, _policy = await create_project(
                session,
                name=project_name,
                mode="balanced",
                fail_mode="closed",
                pinned_system_prompt_hash=None,
                store_raw_text=False,
                retention_days=30,
                policy_yaml=policy_yaml,
            )
            await create_admin_user(
                session,
                project_id=project.id,
                email=normalized,
                password_hash=hash_password(password),
                role="org_admin",
            )
            return BootstrapResult(
                project_id=str(project.id),
                project_api_key=raw_key,
                email=normalized,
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
    parser = argparse.ArgumentParser(description="Create the first Custos project and Org Admin.")
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL"),
        help="Defaults to $DATABASE_URL.",
    )
    parser.add_argument("--email", required=True, help="Email of the first Org Admin.")
    parser.add_argument(
        "--password",
        default=os.environ.get("CUSTOS_BOOTSTRAP_PASSWORD"),
        help="Defaults to $CUSTOS_BOOTSTRAP_PASSWORD, then to a prompt.",
    )
    parser.add_argument("--project-name", default=DEFAULT_PROJECT)
    args = parser.parse_args()

    if not args.database_url:
        raise SystemExit("Set DATABASE_URL or pass --database-url.")
    password = args.password
    if not password:
        password = getpass.getpass("Password for the first Org Admin: ")

    try:
        result = asyncio.run(
            bootstrap(
                args.database_url,
                email=args.email,
                password=password,
                project_name=args.project_name,
            )
        )
    except BootstrapError as exc:
        raise SystemExit(f"Bootstrap refused: {exc}") from None

    print(f"project: {result.project_id}")
    print(f"org admin: {result.email}")
    print(f"project api key: {result.project_api_key}")


if __name__ == "__main__":
    main()
