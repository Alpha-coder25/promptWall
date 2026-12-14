"""Signed single-use authorizations and their atomic consumption.

An allowed gate call returns a signed authorization. The connector must present it to
`POST /v1/tools/consume` before it acts. Consumption is one-shot: the first consume
marks the row `consumed`, and every later consume of the same token is refused.

The token is `version.key_id.body.signature`. `body` is base64url JSON of the claims and
`signature` is HMAC-SHA256 over `version.key_id.body` with the project signing key. The
database keeps the nonce, so a token that was never issued is refused even when the
signature is valid.

The token lifetime is a local default until `docs/open-questions.md` fixes it.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from custos.core.config import Settings
from custos.storage.models import ToolAuthorization
from custos.telemetry.logging import get_logger

AUTH_VERSION = "v1"
AUTH_KEY_ID = "k1"
NORMAL_TTL = timedelta(minutes=5)

logger = get_logger("custos.authorizations")


class AuthorizationInvalid(RuntimeError):
    """The token is malformed, unsigned, or was never issued for this project."""


class AuthorizationReplay(RuntimeError):
    """The authorization was already consumed."""


class AuthorizationMismatch(RuntimeError):
    """The request tool or argument hash does not match the authorization."""


class AuthorizationExpired(RuntimeError):
    """The authorization lifetime ended."""


@dataclass(frozen=True)
class AuthorizationClaims:
    project_id: uuid.UUID
    agent_id: uuid.UUID
    tool_call_id: uuid.UUID
    tool: str
    arguments_hash: str
    nonce: str
    key_id: str
    issued_at: datetime
    expires_at: datetime
    kind: str = "normal"
    approval_id: uuid.UUID | None = None


@dataclass(frozen=True)
class IssuedAuthorization:
    token: str
    nonce: str
    kind: str
    issued_at: datetime
    expires_at: datetime

    def to_response(self) -> dict[str, Any]:
        return {
            "token": self.token,
            "kind": self.kind,
            "expires_at": self.expires_at.isoformat(),
        }


def authorization_key(settings: Settings) -> bytes:
    """Derive the authorization signing key.

    The key is separate from the session key, so an authorization token is never a
    session token. When `SESSION_SECRET` is unset, `ADMIN_TOKEN` seeds the key, as it
    does for sessions in local development.
    """
    if settings.session_secret is not None:
        base = settings.session_secret.get_secret_value().encode("utf-8")
    else:
        base = settings.admin_token.get_secret_value().encode("utf-8")
    return hmac.new(base, b"custos-authorization-v1", hashlib.sha256).digest()


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def _sign(secret: bytes, signing_input: str) -> str:
    return _b64encode(hmac.new(secret, signing_input.encode("ascii"), hashlib.sha256).digest())


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


def _parse_iso(value: Any) -> datetime:
    if not isinstance(value, str):
        raise AuthorizationInvalid("claim is not a timestamp")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        raise AuthorizationInvalid("claim is not a timestamp") from None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def _parse_uuid(value: Any) -> uuid.UUID:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError):
        raise AuthorizationInvalid("claim is not an identifier") from None


def issue_authorization(
    *,
    secret: bytes,
    project_id: uuid.UUID,
    agent_id: uuid.UUID,
    tool_call_id: uuid.UUID,
    tool: str,
    arguments_hash: str,
    kind: str = "normal",
    approval_id: uuid.UUID | None = None,
    ttl: timedelta = NORMAL_TTL,
    now: datetime | None = None,
) -> IssuedAuthorization:
    """Build one signed authorization token. The caller stores the returned nonce."""
    issued_at = now or datetime.now(UTC)
    expires_at = issued_at + ttl
    claims = AuthorizationClaims(
        project_id=project_id,
        agent_id=agent_id,
        tool_call_id=tool_call_id,
        tool=tool,
        arguments_hash=arguments_hash,
        nonce=secrets.token_urlsafe(24),
        key_id=AUTH_KEY_ID,
        issued_at=issued_at,
        expires_at=expires_at,
        kind=kind,
        approval_id=approval_id,
    )
    payload = {
        "project_id": str(claims.project_id),
        "agent_id": str(claims.agent_id),
        "tool_call_id": str(claims.tool_call_id),
        "tool": claims.tool,
        "arguments_hash": claims.arguments_hash,
        "nonce": claims.nonce,
        "issued_at": _iso(claims.issued_at),
        "expires_at": _iso(claims.expires_at),
        "kind": claims.kind,
        "approval_id": str(claims.approval_id) if claims.approval_id else None,
    }
    body = _b64encode(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())
    signing_input = f"{AUTH_VERSION}.{AUTH_KEY_ID}.{body}"
    token = f"{signing_input}.{_sign(secret, signing_input)}"
    return IssuedAuthorization(
        token=token,
        nonce=claims.nonce,
        kind=claims.kind,
        issued_at=claims.issued_at,
        expires_at=claims.expires_at,
    )


def read_authorization(token: str, secret: bytes) -> AuthorizationClaims:
    """Verify the signature and return the claims. Raise `AuthorizationInvalid`."""
    parts = token.split(".")
    if len(parts) != 4:
        raise AuthorizationInvalid("token has the wrong shape")
    version, key_id, body, signature = parts
    if version != AUTH_VERSION or key_id != AUTH_KEY_ID:
        raise AuthorizationInvalid("token version or key is not supported")
    if not hmac.compare_digest(signature, _sign(secret, f"{version}.{key_id}.{body}")):
        raise AuthorizationInvalid("token signature does not match")
    try:
        payload = json.loads(_b64decode(body))
    except ValueError:
        raise AuthorizationInvalid("token body is not JSON") from None
    if not isinstance(payload, dict):
        raise AuthorizationInvalid("token body is not an object")

    kind = payload.get("kind")
    if kind not in {"normal", "exception"}:
        raise AuthorizationInvalid("token kind is not supported")
    tool = payload.get("tool")
    arguments_hash = payload.get("arguments_hash")
    nonce = payload.get("nonce")
    if not isinstance(tool, str) or not isinstance(arguments_hash, str):
        raise AuthorizationInvalid("token is missing the tool binding")
    if not isinstance(nonce, str) or not nonce:
        raise AuthorizationInvalid("token is missing its nonce")
    approval_id = payload.get("approval_id")
    return AuthorizationClaims(
        project_id=_parse_uuid(payload.get("project_id")),
        agent_id=_parse_uuid(payload.get("agent_id")),
        tool_call_id=_parse_uuid(payload.get("tool_call_id")),
        tool=tool,
        arguments_hash=arguments_hash,
        nonce=nonce,
        key_id=key_id,
        issued_at=_parse_iso(payload.get("issued_at")),
        expires_at=_parse_iso(payload.get("expires_at")),
        kind=kind,
        approval_id=_parse_uuid(approval_id) if approval_id else None,
    )


def _is_expired(expires_at: datetime, now: datetime) -> bool:
    # SQLite returns naive datetimes; the database stores UTC.
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at <= now


async def load_authorization(
    session: AsyncSession, *, project_id: uuid.UUID, nonce: str
) -> ToolAuthorization | None:
    from sqlalchemy import select

    result = await session.execute(
        select(ToolAuthorization).where(
            ToolAuthorization.project_id == project_id,
            ToolAuthorization.nonce == nonce,
        )
    )
    return result.scalar_one_or_none()


async def consume_authorization(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    token: str,
    tool: str,
    arguments_hash: str,
    secret: bytes,
    now: datetime | None = None,
) -> tuple[datetime, uuid.UUID]:
    """Burn one authorization. Return `(consumed_at, execution_id)`.

    The update is conditional on `status = 'issued'`, so two connectors that race on one
    token cannot both win: the loser sees zero updated rows and gets a replay error.
    """
    claims = read_authorization(token, secret)
    if claims.project_id != project_id:
        raise AuthorizationInvalid("token belongs to another project")

    record = await load_authorization(session, project_id=project_id, nonce=claims.nonce)
    if record is None:
        raise AuthorizationInvalid("token was never issued")

    current = now or datetime.now(UTC)
    if record.status == "consumed":
        raise AuthorizationReplay("this authorization was already consumed")
    if record.status in {"expired", "revoked"}:
        raise AuthorizationExpired("this authorization is no longer valid")
    if _is_expired(record.expires_at, current) or _is_expired(claims.expires_at, current):
        record.status = "expired"
        await session.commit()
        raise AuthorizationExpired("this authorization has expired")
    if record.tool_call_id != claims.tool_call_id:
        raise AuthorizationMismatch("token does not match the stored authorization")
    if record.arguments_hash != claims.arguments_hash:
        raise AuthorizationMismatch("token does not match the stored authorization")
    if tool != claims.tool or arguments_hash != claims.arguments_hash:
        raise AuthorizationMismatch("the request does not match the authorized action")

    execution_id = uuid.uuid4()
    result = await session.execute(
        update(ToolAuthorization)
        .where(
            ToolAuthorization.id == record.id,
            ToolAuthorization.status == "issued",
        )
        .values(status="consumed", consumed_at=current, execution_id=execution_id)
    )
    if getattr(result, "rowcount", 0) != 1:
        await session.rollback()
        raise AuthorizationReplay("this authorization was already consumed")
    await session.commit()
    logger.info(
        "authorization_consumed",
        project_id=str(project_id),
        authorization_id=str(record.id),
        agent_id=str(record.agent_id),
        tool=claims.tool,
    )
    return current, execution_id


__all__ = [
    "AUTH_KEY_ID",
    "AUTH_VERSION",
    "NORMAL_TTL",
    "AuthorizationClaims",
    "AuthorizationExpired",
    "AuthorizationInvalid",
    "AuthorizationMismatch",
    "AuthorizationReplay",
    "IssuedAuthorization",
    "authorization_key",
    "consume_authorization",
    "issue_authorization",
    "load_authorization",
    "read_authorization",
]
