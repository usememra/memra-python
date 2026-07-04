"""Tests for memory CRUD, batch, supersede, and chain operations."""

from __future__ import annotations

from memra import BatchResult, BulkDeleteResult, Memory, MemoryList, MemraClient


def test_add_memory(mock_client: MemraClient) -> None:
    """add() returns a Memory with correct fields."""
    mem = mock_client.memories.add(
        content="User prefers dark mode",
        tenant_id="tenant_abc",
        project_id="proj_test",
        type="preference",
        importance=7,
        tags=["ui", "settings"],
    )
    assert isinstance(mem, Memory)
    assert mem.id == "mem_test123"
    assert mem.content == "User prefers dark mode"
    assert mem.tenant_id == "tenant_abc"
    assert mem.type == "preference"
    assert mem.importance == 7
    assert mem.tags == ["ui", "settings"]


def test_add_memory_write_response_v45_fields(mock_client: MemraClient) -> None:
    """Write responses carry revision, embedding_status, and conflicts (v4.5.0)."""
    mem = mock_client.memories.add(
        content="User prefers dark mode",
        tenant_id="tenant_abc",
        project_id="proj_test",
    )
    assert mem.revision == 1042
    assert mem.embedding_status == "complete"
    assert mem.conflicts == []


def test_add_memory_conflicts_parsed() -> None:
    """Conflicts on create are parsed into MemoryConflict models."""
    import httpx

    from memra import MemoryConflict
    from memra.resources.memories import MemoryResource
    from tests.conftest import MEMORY_JSON

    payload = {
        **MEMORY_JSON,
        "conflicts": [
            {"memory_id": "mem_old1", "preview": "User prefers light mode", "confidence": 0.9312},
        ],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(201, json=payload)

    http = httpx.Client(base_url="http://test.local/v1", transport=httpx.MockTransport(handler))
    memories = MemoryResource(http)
    mem = memories.add(content="User prefers dark mode", tenant_id="t1", project_id="p1")
    assert mem.conflicts is not None
    assert len(mem.conflicts) == 1
    conflict = mem.conflicts[0]
    assert isinstance(conflict, MemoryConflict)
    assert conflict.memory_id == "mem_old1"
    assert conflict.preview == "User prefers light mode"
    assert conflict.confidence == 0.9312


def test_list_memories(mock_client: MemraClient) -> None:
    """list() returns a MemoryList with memories and pagination."""
    result = mock_client.memories.list(tenant_id="tenant_abc")
    assert isinstance(result, MemoryList)
    assert len(result.memories) == 2
    assert result.total == 2
    assert result.has_more is False


def test_get_memory(mock_client: MemraClient) -> None:
    """get() returns a Memory by ID."""
    mem = mock_client.memories.get("mem_test123")
    assert isinstance(mem, Memory)
    assert mem.id == "mem_test123"
    assert mem.content == "User prefers dark mode"


def test_update_memory(mock_client: MemraClient) -> None:
    """update() returns the updated Memory."""
    mem = mock_client.memories.update("mem_test123", content="Updated content", importance=9)
    assert isinstance(mem, Memory)
    assert mem.content == "Updated content"
    assert mem.importance == 9


def test_delete_memory(mock_client: MemraClient) -> None:
    """delete() returns None (204 No Content)."""
    result = mock_client.memories.delete("mem_test123")
    assert result is None


def test_delete_tenant(mock_client: MemraClient) -> None:
    """delete_tenant() returns BulkDeleteResult with deleted count."""
    result = mock_client.memories.delete_tenant(tenant_id="tenant_abc")
    assert isinstance(result, BulkDeleteResult)
    assert result.deleted == 5


def test_batch_add(mock_client: MemraClient) -> None:
    """batch() returns BatchResult with totals."""
    memories = [
        {"content": "mem1", "tenant_id": "t1", "project_id": "p1"},
        {"content": "mem2", "tenant_id": "t1", "project_id": "p1"},
        {"content": "dup", "tenant_id": "t1", "project_id": "p1"},
    ]
    result = mock_client.memories.batch(memories)
    assert isinstance(result, BatchResult)
    assert result.total == 3
    assert result.created == 2
    assert result.duplicates == 1
    assert result.errors == 0
    assert len(result.results) == 3


def test_supersede_memory(mock_client: MemraClient) -> None:
    """supersede() returns the superseded Memory."""
    mem = mock_client.memories.supersede("mem_test123", "mem_new")
    assert isinstance(mem, Memory)
    assert mem.superseded_by == "mem_new"
    assert mem.status == "superseded"


def test_chain_memory(mock_client: MemraClient) -> None:
    """chain() returns a list of Memory objects."""
    chain = mock_client.memories.chain("mem_test123")
    assert isinstance(chain, list)
    assert len(chain) == 2
    assert all(isinstance(m, Memory) for m in chain)
    assert chain[0].id == "mem_test123"
    assert chain[1].id == "mem_new"
