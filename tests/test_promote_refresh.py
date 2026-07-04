"""Tests for memory promote() and refresh() helpers.

Server contract (verified 2026-04-19):
  POST /v1/memories/{id}/promote
    body: {target_namespace?, promoted_by?}  -- NOT `scope`
    200: partial object {id, trust_state, tenant_id, verified_by, verification_method,
                         metadata, project_id, type, importance}
  POST /v1/memories/{id}/refresh
    body: {} (empty JSON object accepted)
    200: health object {memory_id, staleness_score, health_status, last_accessed_at,
                        age_days, recommended_action, decay_rate, type}
"""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from memra import AsyncMemraClient, MemoryHealth, MemraClient, MemraNotFoundError, PromotionResult

PROMOTION_JSON: dict[str, Any] = {
    "id": "mem_test123",
    "trust_state": "verified",
    "tenant_id": "tenant_abc",
    "verified_by": "agent_1",
    "verification_method": "api",
    "metadata": {"session": "s1"},
    "project_id": "proj_test",
    "type": "preference",
    "importance": 7,
}

HEALTH_JSON: dict[str, Any] = {
    "memory_id": "mem_test123",
    "staleness_score": 0,
    "health_status": "fresh",
    "last_accessed_at": "2026-04-19T12:00:00Z",
    "age_days": 3,
    "recommended_action": "keep",
    "decay_rate": 0.02,
    "type": "preference",
}


def handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    method = request.method
    if path == "/v1/memories/mem_test123/promote" and method == "POST":
        return httpx.Response(200, json=PROMOTION_JSON)
    if path == "/v1/memories/mem_test123/refresh" and method == "POST":
        return httpx.Response(200, json=HEALTH_JSON)
    if path == "/v1/memories/missing/promote" and method == "POST":
        return httpx.Response(
            404,
            json={"error": {"code": "memory_not_found", "message": "Not found"}},
        )
    if path == "/v1/memories/missing/refresh" and method == "POST":
        return httpx.Response(
            404,
            json={"error": {"code": "memory_not_found", "message": "Not found"}},
        )
    return httpx.Response(404, json={"error": {"code": "not_found", "message": "Not found"}})


async def async_handler(request: httpx.Request) -> httpx.Response:
    return handler(request)


@pytest.fixture
def sync_client() -> MemraClient:
    transport = httpx.MockTransport(handler)
    client = MemraClient.__new__(MemraClient)
    client._http = httpx.Client(
        base_url="http://test.local/v1",
        headers={"Authorization": "Bearer test_key", "Accept": "application/json"},
        transport=transport,
    )
    from memra.resources.memories import MemoryResource

    client.memories = MemoryResource(client._http)
    return client


@pytest.fixture
def async_client() -> AsyncMemraClient:
    transport = httpx.MockTransport(async_handler)
    client = AsyncMemraClient.__new__(AsyncMemraClient)
    client._http = httpx.AsyncClient(
        base_url="http://test.local/v1",
        headers={"Authorization": "Bearer test_key", "Accept": "application/json"},
        transport=transport,
    )
    from memra.resources.memories import AsyncMemoryResource

    client.memories = AsyncMemoryResource(client._http)
    return client


def test_promote_returns_promotion_result(sync_client: MemraClient) -> None:
    result = sync_client.memories.promote(
        "mem_test123",
        target_namespace="workspace.shared",
        promoted_by="agent_1",
    )
    assert isinstance(result, PromotionResult)
    assert result.id == "mem_test123"
    assert result.trust_state == "verified"
    assert result.verified_by == "agent_1"
    assert result.verification_method == "api"
    assert result.project_id == "proj_test"
    assert result.type == "preference"
    assert result.importance == 7


def test_promote_without_optional_args(sync_client: MemraClient) -> None:
    result = sync_client.memories.promote("mem_test123")
    assert isinstance(result, PromotionResult)
    assert result.trust_state == "verified"


def test_promote_404(sync_client: MemraClient) -> None:
    with pytest.raises(MemraNotFoundError):
        sync_client.memories.promote("missing")


def test_refresh_returns_health(sync_client: MemraClient) -> None:
    result = sync_client.memories.refresh("mem_test123")
    assert isinstance(result, MemoryHealth)
    assert result.memory_id == "mem_test123"
    assert result.staleness_score == 0
    assert result.health_status == "fresh"
    assert result.age_days == 3


def test_refresh_404(sync_client: MemraClient) -> None:
    with pytest.raises(MemraNotFoundError):
        sync_client.memories.refresh("missing")


@pytest.mark.asyncio
async def test_async_promote(async_client: AsyncMemraClient) -> None:
    result = await async_client.memories.promote("mem_test123", target_namespace="ns")
    assert isinstance(result, PromotionResult)
    assert result.id == "mem_test123"


@pytest.mark.asyncio
async def test_async_refresh(async_client: AsyncMemraClient) -> None:
    result = await async_client.memories.refresh("mem_test123")
    assert isinstance(result, MemoryHealth)
    assert result.memory_id == "mem_test123"
