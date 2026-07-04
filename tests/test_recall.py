"""Tests for recall (semantic search) operations."""

from __future__ import annotations

import json

import httpx

from memra import MemraClient, RecallResult
from memra.resources.memories import MemoryResource
from tests.conftest import RECALL_RESULT_JSON


def test_recall_basic(mock_client: MemraClient) -> None:
    """recall() returns RecallResult with data and meta."""
    result = mock_client.memories.recall(
        query="What does the user prefer?",
        tenant_id="tenant_abc",
        project_id="proj_test",
    )
    assert isinstance(result, RecallResult)
    assert len(result.data) == 2
    assert result.data[0].content == "User prefers dark mode"


def test_recall_result_has_scores(mock_client: MemraClient) -> None:
    """Each item in recall data has a score field."""
    result = mock_client.memories.recall(
        query="preferences",
        tenant_id="tenant_abc",
        project_id="proj_test",
    )
    for item in result.data:
        assert hasattr(item, "score")
        assert isinstance(item.score, float)
    assert result.data[0].score == 0.92
    assert result.data[1].score == 0.85


def test_recall_meta_fields(mock_client: MemraClient) -> None:
    """meta has total_candidates, returned, scoring, query_cached, response_cached."""
    result = mock_client.memories.recall(
        query="test",
        tenant_id="tenant_abc",
        project_id="proj_test",
    )
    meta = result.meta
    assert meta.total_candidates == 42
    assert meta.returned == 2
    assert meta.scoring == "default"
    assert meta.query_cached is False
    assert meta.response_cached is False


def test_recall_items_have_staleness_fields(mock_client: MemraClient) -> None:
    """Each recall item carries staleness_score, staleness_status, last_confirmed (v4.5.0)."""
    result = mock_client.memories.recall(
        query="preferences",
        tenant_id="tenant_abc",
        project_id="proj_test",
    )
    assert result.data[0].staleness_score == 12
    assert result.data[0].staleness_status == "fresh"
    assert result.data[0].last_confirmed is not None
    assert result.data[1].staleness_score == 68
    assert result.data[1].staleness_status == "stale"
    assert result.data[1].last_confirmed is None


def test_recall_max_tokens_populates_meta_budget(mock_client: MemraClient) -> None:
    """max_tokens triggers token-budget recall; meta gains token_budget/tokens_used."""
    result = mock_client.memories.recall(
        query="preferences",
        tenant_id="tenant_abc",
        project_id="proj_test",
        max_tokens=500,
    )
    assert result.meta.token_budget == 500
    assert result.meta.tokens_used == 480


def test_recall_meta_budget_absent_without_max_tokens(mock_client: MemraClient) -> None:
    """Without max_tokens, meta.token_budget/tokens_used are None."""
    result = mock_client.memories.recall(
        query="preferences",
        tenant_id="tenant_abc",
        project_id="proj_test",
    )
    assert result.meta.token_budget is None
    assert result.meta.tokens_used is None


def test_recall_v45_params_sent_in_body() -> None:
    """New v4.5.0 recall params are serialized into the request body."""
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json=RECALL_RESULT_JSON)

    http = httpx.Client(base_url="http://test.local/v1", transport=httpx.MockTransport(handler))
    memories = MemoryResource(http)
    memories.recall(
        query="q",
        tenant_id="tenant_abc",
        project_id="proj_test",
        wait_for_revision=1042,
        max_tokens=800,
        not_tags=["archived"],
        since="2026-01-01",
        until="2026-07-01",
        used_ids=["mem_test123"],
    )
    body = captured["body"]
    assert body["wait_for_revision"] == 1042
    assert body["max_tokens"] == 800
    assert body["not_tags"] == ["archived"]
    assert body["since"] == "2026-01-01"
    assert body["until"] == "2026-07-01"
    assert body["used_ids"] == ["mem_test123"]


def test_recall_v45_params_omitted_when_unset() -> None:
    """Unset v4.5.0 params are filtered out of the request body entirely."""
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json=RECALL_RESULT_JSON)

    http = httpx.Client(base_url="http://test.local/v1", transport=httpx.MockTransport(handler))
    memories = MemoryResource(http)
    memories.recall(query="q", tenant_id="tenant_abc", project_id="proj_test")
    body = captured["body"]
    for key in ("wait_for_revision", "max_tokens", "not_tags", "since", "until", "used_ids"):
        assert key not in body
