"""Tests for HTTP error -> MemraError mapping."""

from __future__ import annotations

import httpx
import pytest

from memra import MemraClient
from memra.exceptions import (
    MemraAuthError,
    MemraError,
    MemraNotFoundError,
    MemraQuotaError,
    MemraServerError,
    MemraValidationError,
)


def _make_error_client(status: int, body: dict | None = None) -> MemraClient:
    """Create a MemraClient that always returns the given error status."""
    error_body = body or {
        "error": {"message": f"Error {status}", "code": "test_error"}
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status,
            json=error_body,
            headers={"content-type": "application/json"},
        )

    transport = httpx.MockTransport(handler)
    client = MemraClient.__new__(MemraClient)
    client._http = httpx.Client(
        base_url="http://test.local/v1",
        headers={"Authorization": "Bearer test"},
        transport=transport,
    )
    from memra.resources.memories import MemoryResource
    from memra.resources.projects import ProjectResource
    from memra.resources.privacy import PrivacyResource
    from memra.resources.usage import UsageResource

    client.memories = MemoryResource(client._http)
    client.projects = ProjectResource(client._http)
    client.privacy = PrivacyResource(client._http)
    client.usage = UsageResource(client._http)
    return client


def test_401_raises_auth_error() -> None:
    """401 responses raise MemraAuthError."""
    client = _make_error_client(401)
    with pytest.raises(MemraAuthError) as exc_info:
        client.memories.get("mem_123")
    assert exc_info.value.status_code == 401
    client.close()


def test_404_raises_not_found() -> None:
    """404 responses raise MemraNotFoundError."""
    client = _make_error_client(404)
    with pytest.raises(MemraNotFoundError) as exc_info:
        client.memories.get("mem_nonexistent")
    assert exc_info.value.status_code == 404
    client.close()


def test_422_raises_validation_error() -> None:
    """422 responses raise MemraValidationError."""
    client = _make_error_client(422)
    with pytest.raises(MemraValidationError) as exc_info:
        client.memories.add(content="", tenant_id="t", project_id="p")
    assert exc_info.value.status_code == 422
    client.close()


def test_429_raises_quota_error() -> None:
    """429 responses raise MemraQuotaError."""
    client = _make_error_client(429)
    with pytest.raises(MemraQuotaError) as exc_info:
        client.memories.list()
    assert exc_info.value.status_code == 429
    client.close()


def test_500_raises_server_error() -> None:
    """500 responses raise MemraServerError."""
    client = _make_error_client(500)
    with pytest.raises(MemraServerError) as exc_info:
        client.memories.list()
    assert exc_info.value.status_code == 500
    client.close()


def test_error_has_body() -> None:
    """Exception body attribute contains the API error JSON."""
    body = {"error": {"message": "Rate limit exceeded", "code": "rate_limited"}}
    client = _make_error_client(429, body=body)
    with pytest.raises(MemraQuotaError) as exc_info:
        client.memories.list()
    assert exc_info.value.body == body
    assert exc_info.value.body["error"]["code"] == "rate_limited"
    client.close()


def test_generic_error_for_unknown_status() -> None:
    """Non-mapped status codes raise base MemraError."""
    client = _make_error_client(403)
    with pytest.raises(MemraError) as exc_info:
        client.memories.list()
    assert exc_info.value.status_code == 403
    # Should not be a more specific subclass
    assert type(exc_info.value) is MemraError
    client.close()
