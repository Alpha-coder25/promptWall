"""Outbound target checks for the tool registry.

Every fetch of a tool server goes through this module. The checks are:

1. The scheme is `http` or `https`; `file`, `ftp` and the rest are refused.
2. The URL carries no user name or password.
3. The host is not a known metadata name.
4. Every address the host resolves to is global. Private, loopback, link-local,
   multicast, reserved and unspecified addresses are refused.
5. A redirect is refused unless the new target passes the same checks.

The guard does not use a proxy, so a name that resolves to a public address and then
changes its answer is a known limit.
"""

from __future__ import annotations

import asyncio
import ipaddress
import socket
from collections.abc import Awaitable, Callable
from typing import Any
from urllib.parse import urlsplit

import httpx

MAX_REDIRECTS = 2
FETCH_TIMEOUT_SECONDS = 5.0

Resolver = Callable[[str, int], Awaitable[list[str]]]

METADATA_HOSTS = frozenset(
    {
        "metadata",
        "metadata.google.internal",
        "metadata.goog",
        "instance-data",
    }
)


class UnsafeTarget(ValueError):
    """The target is not allowed. `code` is a stable wire value."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    mapped = getattr(ip, "ipv4_mapped", None)
    if mapped is not None:
        ip = mapped
    return ip.is_global


async def _system_resolver(host: str, port: int) -> list[str]:
    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise UnsafeTarget("unresolvable_host", f"Cannot resolve host {host!r}.") from exc
    addresses: list[str] = []
    for info in infos:
        address = str(info[4][0])
        if address not in addresses:
            addresses.append(address)
    if not addresses:
        raise UnsafeTarget("unresolvable_host", f"Cannot resolve host {host!r}.")
    return addresses


async def check_url(
    url: str,
    *,
    resolver: Resolver | None = None,
    allow_private: bool = False,
) -> list[str]:
    """Return the resolved addresses. Raise `UnsafeTarget` when the URL is refused.

    `allow_private` is for a local demo only. It skips the global-address check.
    """
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"}:
        raise UnsafeTarget("unsafe_scheme", f"Scheme {parsed.scheme or '(none)'!r} is not allowed.")
    if parsed.username or parsed.password:
        raise UnsafeTarget("credentials_in_url", "A target URL must not carry credentials.")
    host = parsed.hostname
    if not host:
        raise UnsafeTarget("missing_host", "A target URL needs a host.")
    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError as exc:
        raise UnsafeTarget("invalid_port", "The target port is not valid.") from exc
    lowered = host.lower().rstrip(".")
    if lowered in METADATA_HOSTS or lowered.endswith(".localhost") or lowered == "localhost":
        raise UnsafeTarget("blocked_host", f"Host {host!r} is not allowed.")

    try:
        literal = ipaddress.ip_address(lowered)
    except ValueError:
        literal = None
    if literal is not None:
        addresses = [str(literal)]
    else:
        addresses = await (resolver or _system_resolver)(lowered, port)

    for address in addresses:
        if not allow_private and not _is_public(address):
            raise UnsafeTarget(
                "blocked_address",
                f"Host {host!r} resolves to a non-public address.",
            )
    return addresses


async def fetch_json(
    url: str,
    *,
    resolver: Resolver | None = None,
    client: httpx.AsyncClient | None = None,
    max_redirects: int = MAX_REDIRECTS,
    allow_private: bool = False,
) -> Any:
    """Fetch JSON with the target checks applied to the URL and every redirect."""
    await check_url(url, resolver=resolver, allow_private=allow_private)
    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=FETCH_TIMEOUT_SECONDS, follow_redirects=False)
    try:
        current = url
        for _hop in range(max_redirects + 1):
            response = await http.get(current, follow_redirects=False)
            if response.is_redirect:
                location = response.headers.get("location")
                if not location:
                    raise UnsafeTarget("bad_redirect", "A redirect had no target.")
                current = str(httpx.URL(current).join(location))
                await check_url(current, resolver=resolver, allow_private=allow_private)
                continue
            if response.status_code >= 400:
                raise UnsafeTarget(
                    "fetch_failed", f"The tool server answered {response.status_code}."
                )
            return response.json()
        raise UnsafeTarget("too_many_redirects", "The tool server redirected too many times.")
    finally:
        if owns_client:
            await http.aclose()


__all__ = ["UnsafeTarget", "check_url", "fetch_json"]
