"""Tests for the memory usage feedback endpoint (v4.5.0)."""

from __future__ import annotations

import json

import httpx

from memra import FeedbackResult, MemraClient
from memra.resources.memories import MemoryResource


def test_feedback(mock_client: MemraClient) -> None:
    """feedback() returns FeedbackResult with updated count."""
    result = mock_client.memories.feedback(
        tenant_id="tenant_abc",
        project_id="proj_test",
        memory_ids=["mem_test123", "mem_test456"],
    )
    assert isinstance(result, FeedbackResult)
    assert result.updated == 2


def test_feedback_request_body() -> None:
    """feedback() POSTs {tenant_id, project_id, memory_ids} to /memories/feedback."""
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        captured["method"] = request.method
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json={"updated": 1})

    http = httpx.Client(base_url="http://test.local/v1", transport=httpx.MockTransport(handler))
    memories = MemoryResource(http)
    memories.feedback(tenant_id="t1", project_id="p1", memory_ids=["mem_a"])

    assert captured["path"] == "/v1/memories/feedback"
    assert captured["method"] == "POST"
    assert captured["body"] == {
        "tenant_id": "t1",
        "project_id": "p1",
        "memory_ids": ["mem_a"],
    }
