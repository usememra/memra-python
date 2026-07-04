"""Tests for entity graph operations (v4.5.0)."""

from __future__ import annotations

import httpx

from memra import Entity, EntityList, EntityMemories, MemraClient
from memra.resources.entities import EntityResource
from tests.conftest import ENTITY_MEMORIES_JSON


def test_list_entities(mock_client: MemraClient) -> None:
    """entities.list() returns an EntityList of Entity items."""
    result = mock_client.entities.list(tenant_id="tenant_abc", project_id="proj_test")
    assert isinstance(result, EntityList)
    assert len(result.entities) == 2
    assert all(isinstance(e, Entity) for e in result.entities)
    assert result.entities[0].name == "PostgreSQL"
    assert result.entities[0].type == "technology"
    assert result.entities[0].is_pii is False
    assert result.entities[0].memory_count == 14


def test_list_entities_pii_stable_ids(mock_client: MemraClient) -> None:
    """PII entities are flagged and appear under stable IDs."""
    result = mock_client.entities.list(tenant_id="tenant_abc", project_id="proj_test")
    pii = result.entities[1]
    assert pii.is_pii is True
    assert pii.name == "pii_a1b2c3"


def test_list_entities_query_params() -> None:
    """entity_type and limit are sent as query params; unset params are omitted."""
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["params"] = dict(request.url.params)
        return httpx.Response(200, json={"entities": []})

    http = httpx.Client(base_url="http://test.local/v1", transport=httpx.MockTransport(handler))
    entities = EntityResource(http)

    entities.list(tenant_id="t1", project_id="p1", entity_type="person", limit=25)
    assert captured["params"] == {
        "tenant_id": "t1",
        "project_id": "p1",
        "entity_type": "person",
        "limit": "25",
    }

    entities.list(tenant_id="t1", project_id="p1")
    assert captured["params"] == {"tenant_id": "t1", "project_id": "p1"}


def test_entity_memories(mock_client: MemraClient) -> None:
    """entities.memories() returns EntityMemories with metadata-only items."""
    result = mock_client.entities.memories(
        "PostgreSQL",
        tenant_id="tenant_abc",
        project_id="proj_test",
    )
    assert isinstance(result, EntityMemories)
    assert result.entity == "PostgreSQL"
    assert result.total == 1
    item = result.memories[0]
    assert item.id == "mem_test123"
    assert item.trust_state == "proposed"
    assert not hasattr(item, "content")


def test_entity_memories_url_encodes_name() -> None:
    """Entity names with spaces/slashes are URL-encoded in the path."""
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.raw_path.decode()
        return httpx.Response(200, json=ENTITY_MEMORIES_JSON)

    http = httpx.Client(base_url="http://test.local/v1", transport=httpx.MockTransport(handler))
    entities = EntityResource(http)
    entities.memories("Ada Lovelace / CTO", tenant_id="t1", project_id="p1")
    path = captured["path"]
    assert isinstance(path, str)
    assert path.startswith("/v1/entities/Ada%20Lovelace%20%2F%20CTO/memories")
