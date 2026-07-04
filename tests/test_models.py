"""Tests for Pydantic model validation."""

from __future__ import annotations

from memra.models import Memory, MemoryListItem, RecallMemory, RecallMeta, RecallResult
from tests.conftest import MEMORY_JSON, RECALL_RESULT_JSON


def test_memory_from_api_response() -> None:
    """Memory validates the full API response shape."""
    mem = Memory.model_validate(MEMORY_JSON)
    assert mem.id == "mem_test123"
    assert mem.content == "User prefers dark mode"
    assert mem.tenant_id == "tenant_abc"
    assert mem.project_id == "proj_test"
    assert mem.type == "preference"
    assert mem.importance == 7
    assert mem.tags == ["ui", "settings"]
    assert mem.source == "chat"
    assert mem.metadata == {"session": "s1"}
    assert mem.embedding_status == "complete"
    assert mem.confidence == 1.0
    assert mem.staleness_score == 0
    assert mem.status == "active"


def test_recall_result_from_api_response() -> None:
    """RecallResult validates the data+meta wrapper."""
    result = RecallResult.model_validate(RECALL_RESULT_JSON)
    assert len(result.data) == 2
    assert isinstance(result.data[0], RecallMemory)
    assert result.data[0].score == 0.92
    assert isinstance(result.meta, RecallMeta)
    assert result.meta.total_candidates == 42


def test_memory_optional_defaults() -> None:
    """Optional fields default correctly when absent."""
    minimal = {
        "id": "mem_min",
        "tenant_id": "t1",
        "project_id": "p1",
        "type": "fact",
        "created_at": "2026-01-01T00:00:00Z",
        "updated_at": "2026-01-01T00:00:00Z",
    }
    mem = Memory.model_validate(minimal)
    assert mem.content is None
    assert mem.source is None
    assert mem.metadata is None
    assert mem.tags == []
    assert mem.importance == 5
    assert mem.embedding_status == "pending"
    assert mem.confidence == 1.0
    assert mem.staleness_score == 0
    assert mem.status == "active"
    assert mem.superseded_by is None
    assert mem.ttl_days is None
    assert mem.soft_ttl_days is None


def test_memory_list_item_no_content() -> None:
    """MemoryListItem can be created without a content field."""
    data = {
        "id": "mem_list",
        "tenant_id": "t1",
        "project_id": "p1",
        "type": "fact",
        "created_at": "2026-01-01T00:00:00Z",
        "updated_at": "2026-01-01T00:00:00Z",
    }
    item = MemoryListItem.model_validate(data)
    assert item.id == "mem_list"
    # MemoryListItem has no content field
    assert not hasattr(item, "content") or "content" not in item.model_fields
