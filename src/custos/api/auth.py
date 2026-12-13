"""Authentication.

There are three separate scopes:

- project keys (`pw_live_...`) for the proxy,
- agent keys (`cst_agent_...`) for the gate,
- dashboard sessions (signed cookie) for `/auth` and `/admin`.

Every `/admin` route uses `require_role(...)`; the Day 9 shared token path is gone.
Mutating cookie-authenticated requests must send the `X-CSRF-Token` header that
`/auth/login` returned. Project keys and agent keys do not use the cookie, so they are
exempt from CSRF.
"""

from __future__ import annotations

import hashlib
import hmac
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from fastapi import Request

from custos.core.authn import SESSION_COOKIE, read_session
from custos.core.config import Settings
from custos.core.context import ProjectContext
from custos.core.policy import PolicyConfig, parse_policy_yaml
from custos.core.rbac import role_allows
from custos.storage.repositories import (
    get_active_policy,
    get_admin_user,
    resolve_agent_key,
    resolve_api_key,
)


class AuthError(Exception):
    """Authentication failure. The API renders one generic 401 for every case."""


class ForbiddenError(Exception):
    """Authenticated, but the role may not perform the action. Renders 403."""


class CsrfError(Exception):
    """The session is valid, but the CSRF header is missing or wrong. Renders 403."""


CSRF_HEADER = "x-csrf-token"
MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


@dataclass(frozen=True)
class UserContext:
    id: uuid.UUID
    project_id: uuid.UUID
    email: str
    role: str
    status: str


@dataclass(frozen=True)
class AgentContext:
    agent_id: uuid.UUID
    project_id: uuid.UUID
    name: str
    environment: str


def _bearer_token(request: Request) -> str | None:
    header = request.headers.get("authorization")
    if not header:
        return None
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def session_key(settings: Settings) -> bytes:
    """Signing key for session cookies.

    `SESSION_SECRET` wins. When it is unset, a key is derived from `ADMIN_TOKEN`, which
    keeps local development working without a second secret. Set `SESSION_SECRET` in
    production; rotating it signs every user out.
    """
    if settings.session_secret is not None:
        return settings.session_secret.get_secret_value().encode("utf-8")
    return hmac.new(
        settings.admin_token.get_secret_value().encode("utf-8"),
        b"custos-session-v1",
        hashlib.sha256,
    ).digest()


async def require_project(request: Request) -> ProjectContext:
    token = _bearer_token(request)
    if token is None:
        raise AuthError("invalid credentials")

    db = request.app.state.db
    async with db.session() as session:
        project = await resolve_api_key(session, token)
        if project is None:
            raise AuthError("invalid credentials")

        policy_row = await get_active_policy(session, project.id)
        if policy_row is not None:
            try:
                policy = parse_policy_yaml(policy_row.policy_yaml)
            except ValueError:
                policy = PolicyConfig()
            policy_version: int | None = policy_row.version
        else:
            policy = PolicyConfig()
            policy_version = None

        return ProjectContext(
            project_id=project.id,
            name=project.name,
            mode=project.mode,
            fail_mode=project.fail_mode,
            pinned_system_prompt_hash=project.pinned_system_prompt_hash,
            store_raw_text=project.store_raw_text,
            policy_version=policy_version,
            policy=policy,
        )


def _session_payload(request: Request) -> dict[str, Any]:
    """Decode the session cookie, or raise the generic 401."""
    settings: Settings = request.app.state.settings
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise AuthError("invalid credentials")
    payload = read_session(token, session_key(settings))
    if payload is None:
        raise AuthError("invalid credentials")
    return payload


def check_csrf(request: Request) -> None:
    """Refuse a cookie-authenticated mutation without the matching CSRF header."""
    if request.method.upper() not in MUTATING_METHODS:
        return
    payload = _session_payload(request)
    supplied = request.headers.get(CSRF_HEADER, "")
    expected = payload["csrf"]
    if not supplied or not hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
        raise CsrfError("The CSRF token is missing or wrong.")


async def require_csrf(request: Request) -> None:
    """FastAPI dependency for a cookie-authenticated mutation outside `require_role`."""
    check_csrf(request)


async def current_user(request: Request) -> UserContext:
    """Resolve the signed session cookie to an active user."""
    payload = _session_payload(request)
    try:
        user_id = uuid.UUID(payload["sub"])
    except ValueError:
        raise AuthError("invalid credentials") from None

    db = request.app.state.db
    async with db.session() as session:
        user = await get_admin_user(session, user_id)
        if user is None or user.status != "active" or user.project_id is None:
            raise AuthError("invalid credentials")
        return UserContext(
            id=user.id,
            project_id=user.project_id,
            email=user.email,
            role=user.role,
            status=user.status,
        )


RoleDependency = Callable[[Request], Awaitable[UserContext]]


def require_role(*allowed: str) -> RoleDependency:
    """FastAPI dependency factory. Use explicit role sets from `core.rbac`."""

    async def dependency(request: Request) -> UserContext:
        check_csrf(request)
        user = await current_user(request)
        if not role_allows(user.role, allowed):
            raise ForbiddenError(f"Role '{user.role}' may not perform this action.")
        return user

    return dependency


async def require_agent(request: Request) -> AgentContext:
    """Authenticate an agent key for `/v1` gate calls. Unknown or disabled agents get 401."""
    token = _bearer_token(request)
    if token is None:
        raise AuthError("invalid credentials")
    db = request.app.state.db
    async with db.session() as session:
        agent = await resolve_agent_key(session, token)
        if agent is None:
            raise AuthError("invalid credentials")
        return AgentContext(
            agent_id=agent.id,
            project_id=agent.project_id,
            name=agent.name,
            environment=agent.environment,
        )
