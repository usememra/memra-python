"""Tests that the default base_url points to the real production API."""

from __future__ import annotations

import pytest

from memra import MemraClient
from memra.async_client import AsyncMemraClient


EXPECTED_DEFAULT = "https://usememra.com/api/v1"


def test_sync_default_base_url_is_production() -> None:
    """Memra() with no base_url points at the real production API."""
    client = MemraClient(api_key="test")
    assert EXPECTED_DEFAULT in str(client._http.base_url)
    client.close()


def test_sync_custom_base_url_is_respected() -> None:
    """Explicit base_url override wins over the default."""
    client = MemraClient(api_key="test", base_url="https://example.com")
    assert "example.com" in str(client._http.base_url)
    assert "usememra.com" not in str(client._http.base_url)
    client.close()


@pytest.mark.asyncio
async def test_async_default_base_url_is_production() -> None:
    """AsyncMemra() with no base_url points at the real production API."""
    client = AsyncMemraClient(api_key="test")
    assert EXPECTED_DEFAULT in str(client._http.base_url)
    await client.aclose()


@pytest.mark.asyncio
async def test_async_custom_base_url_is_respected() -> None:
    """Explicit base_url override wins over the default on the async client."""
    client = AsyncMemraClient(api_key="test", base_url="https://example.com")
    assert "example.com" in str(client._http.base_url)
    assert "usememra.com" not in str(client._http.base_url)
    await client.aclose()
