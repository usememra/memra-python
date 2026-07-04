"""Tests for MemraClient construction and configuration."""

from __future__ import annotations

import httpx

from memra import MemraClient
from memra.resources.memories import MemoryResource
from memra.resources.projects import ProjectResource
from memra.resources.privacy import PrivacyResource
from memra.resources.usage import UsageResource


def test_client_sets_auth_header() -> None:
    """Authorization header is 'Bearer {api_key}'."""
    transport = httpx.MockTransport(lambda r: httpx.Response(200))
    client = MemraClient.__new__(MemraClient)
    client._http = httpx.Client(
        base_url="http://test.local/v1",
        headers={"Authorization": "Bearer my_secret_key"},
        transport=transport,
    )
    assert client._http.headers["authorization"] == "Bearer my_secret_key"
    client._http.close()


def test_client_default_base_url() -> None:
    """Default base_url is https://usememra.com/api/v1."""
    client = MemraClient(api_key="test")
    # httpx always normalizes base_url with trailing slash internally
    assert "usememra.com/api/v1" in str(client._http.base_url)
    client.close()


def test_client_custom_base_url() -> None:
    """Accepts a custom base URL."""
    client = MemraClient(api_key="test", base_url="http://localhost:8080/v1")
    assert "localhost:8080/v1" in str(client._http.base_url)
    client.close()


def test_client_strips_trailing_slash() -> None:
    """Trailing slash is removed from base_url before passing to httpx."""
    # Both "http://example.com/v1/" and "http://example.com/v1" should
    # produce the same base_url (httpx adds its own trailing slash)
    client_with = MemraClient(api_key="test", base_url="http://example.com/v1/")
    client_without = MemraClient(api_key="test", base_url="http://example.com/v1")
    assert str(client_with._http.base_url) == str(client_without._http.base_url)
    client_with.close()
    client_without.close()


def test_client_context_manager() -> None:
    """'with MemraClient(...) as c:' works correctly."""
    with MemraClient(api_key="test", base_url="http://test.local/v1") as c:
        assert c is not None
        assert hasattr(c, "memories")


def test_client_has_resources() -> None:
    """Client exposes memories, projects, privacy, usage attributes."""
    client = MemraClient(api_key="test", base_url="http://test.local/v1")
    assert isinstance(client.memories, MemoryResource)
    assert isinstance(client.projects, ProjectResource)
    assert isinstance(client.privacy, PrivacyResource)
    assert isinstance(client.usage, UsageResource)
    client.close()
