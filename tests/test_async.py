"""Tests for AsyncMemraClient."""

from __future__ import annotations

import pytest

from memra import AsyncMemraClient, Memory, ProjectList, RecallResult


@pytest.mark.asyncio
async def test_async_context_manager() -> None:
    """'async with AsyncMemraClient(...)' works correctly."""
    import httpx
    from tests.conftest import async_mock_handler

    transport = httpx.MockTransport(async_mock_handler)
    async with AsyncMemraClient.__new__(AsyncMemraClient) as c:
        c._http = httpx.AsyncClient(
            base_url="http://test.local/v1",
            headers={"Authorization": "Bearer test"},
            transport=transport,
        )
        from memra.resources.memories import AsyncMemoryResource
        c.memories = AsyncMemoryResource(c._http)
        assert c is not None


@pytest.mark.asyncio
async def test_async_add_memory(async_mock_client: AsyncMemraClient) -> None:
    """await client.memories.add() returns Memory."""
    mem = await async_mock_client.memories.add(
        content="User prefers dark mode",
        tenant_id="tenant_abc",
        project_id="proj_test",
    )
    assert isinstance(mem, Memory)
    assert mem.id == "mem_test123"
    assert mem.content == "User prefers dark mode"


@pytest.mark.asyncio
async def test_async_recall(async_mock_client: AsyncMemraClient) -> None:
    """await client.memories.recall() returns RecallResult."""
    result = await async_mock_client.memories.recall(
        query="preferences",
        tenant_id="tenant_abc",
        project_id="proj_test",
    )
    assert isinstance(result, RecallResult)
    assert len(result.data) == 2
    assert result.data[0].score == 0.92


@pytest.mark.asyncio
async def test_async_list_projects(async_mock_client: AsyncMemraClient) -> None:
    """await client.projects.list() returns ProjectList."""
    result = await async_mock_client.projects.list()
    assert isinstance(result, ProjectList)
    assert len(result.projects) == 1
    assert result.total == 1


@pytest.mark.asyncio
async def test_async_recall_v45_params(async_mock_client: AsyncMemraClient) -> None:
    """Async recall accepts the v4.5.0 params and parses token-budget meta."""
    result = await async_mock_client.memories.recall(
        query="preferences",
        tenant_id="tenant_abc",
        project_id="proj_test",
        wait_for_revision=1042,
        max_tokens=500,
        not_tags=["archived"],
        since="2026-01-01",
        until="2026-07-01",
        used_ids=["mem_test123"],
    )
    assert isinstance(result, RecallResult)
    assert result.meta.token_budget == 500
    assert result.meta.tokens_used == 480
    assert result.data[0].staleness_status == "fresh"


@pytest.mark.asyncio
async def test_async_feedback(async_mock_client: AsyncMemraClient) -> None:
    """await client.memories.feedback() returns FeedbackResult."""
    from memra import FeedbackResult

    result = await async_mock_client.memories.feedback(
        tenant_id="tenant_abc",
        project_id="proj_test",
        memory_ids=["mem_test123"],
    )
    assert isinstance(result, FeedbackResult)
    assert result.updated == 1


@pytest.mark.asyncio
async def test_async_list_entities(async_mock_client: AsyncMemraClient) -> None:
    """await client.entities.list() returns EntityList."""
    from memra import EntityList

    result = await async_mock_client.entities.list(
        tenant_id="tenant_abc", project_id="proj_test"
    )
    assert isinstance(result, EntityList)
    assert len(result.entities) == 2


@pytest.mark.asyncio
async def test_async_entity_memories(async_mock_client: AsyncMemraClient) -> None:
    """await client.entities.memories() returns EntityMemories."""
    from memra import EntityMemories

    result = await async_mock_client.entities.memories(
        "PostgreSQL", tenant_id="tenant_abc", project_id="proj_test"
    )
    assert isinstance(result, EntityMemories)
    assert result.entity == "PostgreSQL"
    assert result.total == 1
