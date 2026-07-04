"""Shared test fixtures with httpx MockTransport."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from memra import AsyncMemraClient, MemraClient

# ---------------------------------------------------------------------------
# Realistic response payloads (match actual Memra API shapes)
# ---------------------------------------------------------------------------

NOW = "2026-04-01T12:00:00Z"

MEMORY_JSON: dict[str, Any] = {
    "id": "mem_test123",
    "content": "User prefers dark mode",
    "tenant_id": "tenant_abc",
    "project_id": "proj_test",
    "type": "preference",
    "importance": 7,
    "tags": ["ui", "settings"],
    "source": "chat",
    "metadata": {"session": "s1"},
    "embedding_status": "complete",
    "revision": 1042,
    "conflicts": [],
    "expires_at": None,
    "confidence": 1.0,
    "staleness_score": 0,
    "last_accessed_at": NOW,
    "status": "active",
    "superseded_by": None,
    "ttl_days": None,
    "soft_ttl_days": None,
    "created_at": NOW,
    "updated_at": NOW,
}

MEMORY_LIST_ITEM_JSON: dict[str, Any] = {
    "id": "mem_test123",
    "tenant_id": "tenant_abc",
    "project_id": "proj_test",
    "type": "preference",
    "importance": 7,
    "tags": ["ui"],
    "source": None,
    "metadata": None,
    "embedding_status": "complete",
    "expires_at": None,
    "confidence": 1.0,
    "staleness_score": 0,
    "last_accessed_at": None,
    "status": "active",
    "superseded_by": None,
    "ttl_days": None,
    "soft_ttl_days": None,
    "created_at": NOW,
    "updated_at": NOW,
}

MEMORY_LIST_JSON: dict[str, Any] = {
    "memories": [MEMORY_LIST_ITEM_JSON, {**MEMORY_LIST_ITEM_JSON, "id": "mem_test456"}],
    "total": 2,
    "limit": 50,
    "offset": 0,
    "has_more": False,
}

RECALL_RESULT_JSON: dict[str, Any] = {
    "data": [
        {
            "id": "mem_test123",
            "content": "User prefers dark mode",
            "score": 0.92,
            "type": "preference",
            "importance": 7,
            "tags": ["ui"],
            "staleness_score": 12,
            "staleness_status": "fresh",
            "last_confirmed": NOW,
            "created_at": NOW,
        },
        {
            "id": "mem_test456",
            "content": "User is a Python developer",
            "score": 0.85,
            "type": "fact",
            "importance": 5,
            "tags": [],
            "staleness_score": 68,
            "staleness_status": "stale",
            "last_confirmed": None,
            "created_at": NOW,
        },
    ],
    "meta": {
        "total_candidates": 42,
        "returned": 2,
        "scoring": "default",
        "query_cached": False,
        "response_cached": False,
    },
}

ENTITY_LIST_JSON: dict[str, Any] = {
    "entities": [
        {"name": "PostgreSQL", "type": "technology", "is_pii": False, "memory_count": 14},
        {"name": "pii_a1b2c3", "type": "person", "is_pii": True, "memory_count": 3},
    ],
}

ENTITY_MEMORIES_JSON: dict[str, Any] = {
    "entity": "PostgreSQL",
    "memories": [
        {
            "id": "mem_test123",
            "type": "preference",
            "importance": 7,
            "tags": ["ui"],
            "tenant_id": "tenant_abc",
            "project_id": "proj_test",
            "trust_state": "proposed",
            "created_at": NOW,
            "updated_at": NOW,
        },
    ],
    "total": 1,
}

BATCH_RESULT_JSON: dict[str, Any] = {
    "total": 3,
    "created": 2,
    "duplicates": 1,
    "errors": 0,
    "results": [
        {"index": 0, "status": "created", "memory": MEMORY_JSON, "error": None},
        {"index": 1, "status": "created", "memory": {**MEMORY_JSON, "id": "mem_test456"}, "error": None},
        {"index": 2, "status": "duplicate", "memory": None, "error": None},
    ],
}

PROJECT_JSON: dict[str, Any] = {
    "id": "proj_test",
    "name": "Test Project",
    "description": "A test project",
    "memory_count": 10,
    "created_at": NOW,
    "updated_at": NOW,
}

PROJECT_LIST_JSON: dict[str, Any] = {
    "projects": [PROJECT_JSON],
    "total": 1,
    "limit": 20,
    "offset": 0,
    "has_more": False,
}

EXPORT_JSON: dict[str, Any] = {
    "account": {
        "id": "acc_123",
        "email": "test@example.com",
        "tier": "dev",
        "created_at": NOW,
    },
    "projects": [{"id": "proj_test", "name": "Test"}],
    "memories": [{"id": "mem_test123", "content": "test"}],
    "exported_at": NOW,
    "format_version": "1.0",
}

ERASURE_REQUEST_JSON: dict[str, Any] = {
    "request_id": "er_abc123",
    "memory_id": "mem_test123",
    "status": "pending",
    "requested_at": NOW,
    "scheduled_deletion_date": "2026-04-08T12:00:00Z",
    "message": "Erasure scheduled",
    "completed_at": None,
    "details": None,
}

USAGE_JSON: dict[str, Any] = {
    "tier": "dev",
    "period_start": "2026-04-01T00:00:00Z",
    "period_end": "2026-05-01T00:00:00Z",
    "memories_stored": {"used": 150, "limit": 10000, "percentage": 1.5},
    "recall_calls": {"used": 42, "limit": 10000, "percentage": 0.42},
    "projects": {"used": 3, "limit": 10, "percentage": 30.0},
}


# ---------------------------------------------------------------------------
# Mock handler
# ---------------------------------------------------------------------------


def mock_handler(request: httpx.Request) -> httpx.Response:
    """Route mock responses based on path and method."""
    path = request.url.path
    method = request.method

    # Memories
    if path == "/v1/memories" and method == "POST":
        return httpx.Response(201, json=MEMORY_JSON)
    if path == "/v1/memories" and method == "GET":
        return httpx.Response(200, json=MEMORY_LIST_JSON)
    if path == "/v1/memories" and method == "DELETE":
        return httpx.Response(200, json={"deleted": 5})
    if path == "/v1/memories/mem_test123" and method == "GET":
        return httpx.Response(200, json=MEMORY_JSON)
    if path == "/v1/memories/mem_test123" and method == "PATCH":
        updated = {**MEMORY_JSON, "content": "Updated content", "importance": 9}
        return httpx.Response(200, json=updated)
    if path == "/v1/memories/mem_test123" and method == "DELETE":
        return httpx.Response(204)

    # Batch
    if path == "/v1/memories/batch" and method == "POST":
        return httpx.Response(201, json=BATCH_RESULT_JSON)

    # Recall
    if path == "/v1/memories/recall" and method == "POST":
        body = json.loads(request.content or b"{}")
        payload = RECALL_RESULT_JSON
        if "max_tokens" in body:
            # Token-budget recall: meta gains token_budget/tokens_used.
            payload = {
                **RECALL_RESULT_JSON,
                "meta": {
                    **RECALL_RESULT_JSON["meta"],
                    "token_budget": body["max_tokens"],
                    "tokens_used": 480,
                },
            }
        return httpx.Response(200, json=payload)

    # Feedback
    if path == "/v1/memories/feedback" and method == "POST":
        body = json.loads(request.content or b"{}")
        return httpx.Response(200, json={"updated": len(body.get("memory_ids", []))})

    # Entities
    if path == "/v1/entities" and method == "GET":
        return httpx.Response(200, json=ENTITY_LIST_JSON)
    if path == "/v1/entities/PostgreSQL/memories" and method == "GET":
        return httpx.Response(200, json=ENTITY_MEMORIES_JSON)

    # Supersede
    if path == "/v1/memories/mem_test123/supersede" and method == "POST":
        superseded = {**MEMORY_JSON, "superseded_by": "mem_new", "status": "superseded"}
        return httpx.Response(200, json=superseded)

    # Chain
    if path == "/v1/memories/mem_test123/chain" and method == "GET":
        return httpx.Response(200, json=[MEMORY_JSON, {**MEMORY_JSON, "id": "mem_new"}])

    # Projects
    if path == "/v1/projects" and method == "POST":
        return httpx.Response(201, json=PROJECT_JSON)
    if path == "/v1/projects" and method == "GET":
        return httpx.Response(200, json=PROJECT_LIST_JSON)
    if path == "/v1/projects/proj_test" and method == "GET":
        return httpx.Response(200, json=PROJECT_JSON)
    if path == "/v1/projects/proj_test" and method == "DELETE":
        return httpx.Response(204)

    # Privacy (export & erasure)
    if path == "/v1/export" and method == "GET":
        return httpx.Response(200, json=EXPORT_JSON)
    if path.startswith("/v1/namespaces/") and path.endswith("/data-export") and method == "GET":
        return httpx.Response(200, json=EXPORT_JSON)
    if path == "/v1/memories/mem_test123/erasure-request" and method == "POST":
        return httpx.Response(201, json={"data": ERASURE_REQUEST_JSON})
    if path == "/v1/memories/mem_test123/erasure-request" and method == "GET":
        return httpx.Response(200, json={"data": ERASURE_REQUEST_JSON})

    # Usage
    if path == "/v1/usage" and method == "GET":
        return httpx.Response(200, json=USAGE_JSON)

    return httpx.Response(404, json={"error": {"message": "Not found", "code": "not_found"}})


async def async_mock_handler(request: httpx.Request) -> httpx.Response:
    """Async wrapper around the sync mock handler."""
    return mock_handler(request)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_client() -> MemraClient:
    """MemraClient with MockTransport (no network calls)."""
    transport = httpx.MockTransport(mock_handler)
    client = MemraClient.__new__(MemraClient)
    client._http = httpx.Client(
        base_url="http://test.local/v1",
        headers={
            "Authorization": "Bearer test_key",
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
        transport=transport,
    )
    from memra.resources.entities import EntityResource
    from memra.resources.privacy import PrivacyResource
    from memra.resources.memories import MemoryResource
    from memra.resources.projects import ProjectResource
    from memra.resources.usage import UsageResource

    client.memories = MemoryResource(client._http)
    client.entities = EntityResource(client._http)
    client.projects = ProjectResource(client._http)
    client.privacy = PrivacyResource(client._http)
    client.usage = UsageResource(client._http)
    return client


@pytest.fixture
def async_mock_client() -> AsyncMemraClient:
    """AsyncMemraClient with async MockTransport (no network calls)."""
    transport = httpx.MockTransport(async_mock_handler)
    client = AsyncMemraClient.__new__(AsyncMemraClient)
    client._http = httpx.AsyncClient(
        base_url="http://test.local/v1",
        headers={
            "Authorization": "Bearer test_key",
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
        transport=transport,
    )
    from memra.resources.entities import AsyncEntityResource
    from memra.resources.privacy import AsyncPrivacyResource
    from memra.resources.memories import AsyncMemoryResource
    from memra.resources.projects import AsyncProjectResource
    from memra.resources.usage import AsyncUsageResource

    client.memories = AsyncMemoryResource(client._http)
    client.entities = AsyncEntityResource(client._http)
    client.projects = AsyncProjectResource(client._http)
    client.privacy = AsyncPrivacyResource(client._http)
    client.usage = AsyncUsageResource(client._http)
    return client
