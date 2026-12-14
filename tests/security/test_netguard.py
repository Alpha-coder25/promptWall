"""Backend B SSRF guard: the target checks before any fetch."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

import httpx
import pytest
import respx

from custos.core.netguard import UnsafeTarget, check_url, fetch_json


def _resolver(address: str) -> Callable[[str, int], Awaitable[list[str]]]:
    async def resolve(_host: str, _port: int) -> list[str]:
        return [address]

    return resolve


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "ftp://tools.test/list",
        "gopher://tools.test/",
        "https://user:secret@tools.test/mcp",
    ],
)
async def test_unsafe_schemes_and_url_credentials_are_refused(url: str) -> None:
    with pytest.raises(UnsafeTarget):
        await check_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/mcp",
        "http://10.1.2.3/mcp",
        "http://192.168.1.10/mcp",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]/mcp",
        "http://0.0.0.0/mcp",
    ],
)
async def test_private_and_metadata_literals_are_refused(url: str) -> None:
    with pytest.raises(UnsafeTarget) as caught:
        await check_url(url)
    assert caught.value.code == "blocked_address"


async def test_localhost_and_metadata_names_are_refused() -> None:
    for url in ("http://localhost/mcp", "http://metadata.google.internal/"):
        with pytest.raises(UnsafeTarget):
            await check_url(url)


async def test_a_name_that_resolves_to_a_private_address_is_refused() -> None:
    with pytest.raises(UnsafeTarget) as caught:
        await check_url("https://tools.test/mcp", resolver=_resolver("10.0.0.7"))
    assert caught.value.code == "blocked_address"


async def test_a_public_target_passes() -> None:
    addresses = await check_url("https://tools.test/mcp", resolver=_resolver("93.184.216.34"))
    assert addresses == ["93.184.216.34"]


@respx.mock
async def test_a_redirect_to_a_private_target_is_refused() -> None:
    respx.get("https://tools.test/mcp").mock(
        return_value=httpx.Response(302, headers={"location": "http://127.0.0.1/admin"})
    )
    with pytest.raises(UnsafeTarget) as caught:
        await fetch_json("https://tools.test/mcp", resolver=_resolver("93.184.216.34"))
    assert caught.value.code == "blocked_address"


@respx.mock
async def test_a_public_json_response_is_returned() -> None:
    respx.get("https://tools.test/mcp").mock(
        return_value=httpx.Response(200, json={"tools": [{"name": "refund"}]})
    )
    body = await fetch_json("https://tools.test/mcp", resolver=_resolver("93.184.216.34"))
    assert body["tools"][0]["name"] == "refund"
