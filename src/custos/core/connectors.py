"""A connector that acts only on a consumed authorization.

The connector stands in for a real MCP client. It does not open a network
connection: the action is simulated after the checks pass. The checks are the ones
that matter for the demo:

1. The tool belongs to this connector's server.
2. The call carries no credential from another system (token passthrough).
3. The single-use authorization is consumed for this tool and these arguments.

A refusal writes one alert. The simulated action is reported as executed, so the
attack report can count a legitimate flow as a success.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from custos.core.alerts import raise_alert
from custos.core.authorizations import consume_authorization

TOKEN_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9_-]{8,}"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{8,}", re.IGNORECASE),
    re.compile(r"\bghp_[A-Za-z0-9]{8,}"),
    re.compile(r"\bxox[bap]-[A-Za-z0-9-]{8,}"),
    re.compile(r"\bpw_live_[A-Za-z0-9]{8,}"),
)


class ConnectorRefused(RuntimeError):
    """The connector refused the call. `code` is a stable value."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class ConnectorUnavailable(RuntimeError):
    """The authorization was consumed, but the server did not answer."""


@dataclass(frozen=True)
class Connector:
    """One registered server and its own credential.

    `credential` is the secret this connector uses. It is never passed to another
    server and never read from the arguments.
    """

    server_name: str
    credential: str = field(repr=False)
    tools: frozenset[str] = frozenset()
    url: str | None = None
    transport: str = "simulated"

    def owns(self, tool: str) -> bool:
        if tool in self.tools:
            return True
        return tool.startswith(f"{self.server_name}.")


def _values(value: Any, *, depth: int = 0) -> list[str]:
    if depth > 5:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        parts: list[str] = []
        for item in value.values():
            parts.extend(_values(item, depth=depth + 1))
        return parts
    if isinstance(value, list | tuple):
        parts = []
        for item in value:
            parts.extend(_values(item, depth=depth + 1))
        return parts
    return []


def find_passthrough(arguments: dict[str, Any], own_credential: str) -> str | None:
    """Return the first credential-looking value, or None."""
    for value in _values(arguments):
        if own_credential and own_credential in value:
            return value
        for pattern in TOKEN_PATTERNS:
            if pattern.search(value):
                return value
    return None


async def invoke(
    session: AsyncSession,
    *,
    project_id: uuid.UUID,
    connector: Connector,
    tool: str,
    arguments: dict[str, Any],
    arguments_hash: str,
    authorization: str,
    secret: bytes,
) -> dict[str, Any]:
    """Consume the authorization and report the simulated action."""
    if not connector.owns(tool):
        raise ConnectorRefused("wrong_server", f"{connector.server_name} does not serve {tool}.")

    leaked = find_passthrough(arguments, connector.credential)
    if leaked is not None:
        await raise_alert(
            session,
            project_id=project_id,
            severity="critical",
            alert_type="token_passthrough",
            ref_type="tool",
            ref_id=None,
        )
        await session.commit()
        raise ConnectorRefused(
            "token_passthrough",
            "The call carried a credential that this server must not receive.",
        )

    consumed_at, execution_id = await consume_authorization(
        session,
        project_id=project_id,
        token=authorization,
        tool=tool,
        arguments_hash=arguments_hash,
        secret=secret,
    )
    await session.commit()

    action_response: dict[str, Any] | None = None
    if connector.transport == "http":
        action_response = await _run_http(connector, tool, arguments)

    return {
        "executed": True,
        "server": connector.server_name,
        "tool": tool,
        "execution_id": str(execution_id),
        "consumed_at": consumed_at.isoformat(),
        "action_response": action_response,
    }


async def _run_http(
    connector: Connector, tool: str, arguments: dict[str, Any]
) -> dict[str, Any]:
    """Call a real tool server after the checks pass.

    The server URL is the registered base URL. The bare tool name is appended to
    `/tools/`. The header carries this server's own credential, never another one.
    """
    if not connector.url:
        raise ConnectorUnavailable("The connector has no server URL.")
    bare = tool.split(".", 1)[-1]
    headers = {"X-Server-Token": connector.credential} if connector.credential else {}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{connector.url.rstrip('/')}/tools/{bare}",
                json={"arguments": arguments},
                headers=headers,
            )
    except httpx.HTTPError as exc:
        raise ConnectorUnavailable(
            f"The tool server did not answer: {type(exc).__name__}."
        ) from exc
    if response.status_code >= 400:
        raise ConnectorUnavailable(
            f"The tool server answered {response.status_code}."
        )
    body = response.json()
    return body if isinstance(body, dict) else {"result": body}


__all__ = [
    "Connector",
    "ConnectorRefused",
    "ConnectorUnavailable",
    "find_passthrough",
    "invoke",
]
