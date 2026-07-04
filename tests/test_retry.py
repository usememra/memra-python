"""Tests for the retry + idempotency layer (offline, MockTransport)."""

from __future__ import annotations

import uuid
from typing import Callable, Union

import httpx
import pytest

from memra import AsyncMemraClient, Memory, MemraClient
from memra._retry import AsyncRetryTransport, RetryTransport, _retry_delay_seconds
from memra.exceptions import MemraQuotaError, MemraValidationError
from memra.resources.memories import AsyncMemoryResource, MemoryResource
from tests.conftest import MEMORY_JSON

_ResponseOrError = Union[httpx.Response, Exception]

# 429 with Retry-After: 0 so retry tests run instantly.
RATE_LIMITED = (429, {"Retry-After": "0"})


def _make_response(item: _ResponseOrError | tuple) -> httpx.Response:
    if isinstance(item, tuple):
        status, headers = item
        return httpx.Response(status, headers=headers, json={"error": {"message": "err", "code": "err"}})
    return item


class Recorder:
    """Scripted handler that records the Idempotency-Key seen on each attempt."""

    def __init__(self, script: list) -> None:
        self.script = list(script)
        self.attempts = 0
        self.idempotency_keys: list[str | None] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.attempts += 1
        self.idempotency_keys.append(request.headers.get("Idempotency-Key"))
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return _make_response(item)


def _sync_memories(handler: Callable, max_retries: int = 3) -> MemoryResource:
    transport = RetryTransport(httpx.MockTransport(handler), max_retries=max_retries)
    http = httpx.Client(base_url="http://test.local/v1", transport=transport)
    return MemoryResource(http)


def _async_memories(handler: Callable, max_retries: int = 3) -> AsyncMemoryResource:
    async def async_handler(request: httpx.Request) -> httpx.Response:
        return handler(request)

    transport = AsyncRetryTransport(httpx.MockTransport(async_handler), max_retries=max_retries)
    http = httpx.AsyncClient(base_url="http://test.local/v1", transport=transport)
    return AsyncMemoryResource(http)


# ---------------------------------------------------------------------------
# Sync retry behavior
# ---------------------------------------------------------------------------


def test_retries_429_then_succeeds() -> None:
    """A 429 is retried and the eventual 201 is returned."""
    recorder = Recorder([RATE_LIMITED, httpx.Response(201, json=MEMORY_JSON)])
    memories = _sync_memories(recorder)
    mem = memories.add(content="x", tenant_id="t1", project_id="p1")
    assert isinstance(mem, Memory)
    assert mem.id == "mem_test123"
    assert recorder.attempts == 2


def test_retries_500_then_succeeds() -> None:
    """A 500 is retried (backoff jitter is capped at 200ms on attempt 0)."""
    recorder = Recorder([httpx.Response(500, json={}), httpx.Response(201, json=MEMORY_JSON)])
    memories = _sync_memories(recorder)
    mem = memories.add(content="x", tenant_id="t1", project_id="p1")
    assert mem.id == "mem_test123"
    assert recorder.attempts == 2


def test_idempotency_key_constant_across_retries() -> None:
    """The Idempotency-Key is generated once and reused on every retry."""
    recorder = Recorder([RATE_LIMITED, RATE_LIMITED, httpx.Response(201, json=MEMORY_JSON)])
    memories = _sync_memories(recorder)
    memories.add(content="x", tenant_id="t1", project_id="p1")
    assert recorder.attempts == 3
    keys = recorder.idempotency_keys
    assert len(set(keys)) == 1
    assert keys[0] is not None
    uuid.UUID(keys[0])  # valid uuid4


def test_idempotency_key_fresh_per_logical_request() -> None:
    """Two separate calls get two different Idempotency-Keys."""
    recorder = Recorder([httpx.Response(201, json=MEMORY_JSON), httpx.Response(201, json=MEMORY_JSON)])
    memories = _sync_memories(recorder)
    memories.add(content="x", tenant_id="t1", project_id="p1")
    memories.add(content="y", tenant_id="t1", project_id="p1")
    assert len(set(recorder.idempotency_keys)) == 2


def test_no_idempotency_key_on_get() -> None:
    """GET requests do not receive an Idempotency-Key header."""
    recorder = Recorder([httpx.Response(200, json=MEMORY_JSON)])
    memories = _sync_memories(recorder)
    memories.get("mem_test123")
    assert recorder.idempotency_keys == [None]


def test_no_retry_on_400() -> None:
    """Non-retryable statuses (400) surface immediately, no retry."""
    recorder = Recorder([httpx.Response(400, json={"error": {"message": "bad", "code": "bad_request"}})])
    memories = _sync_memories(recorder)
    with pytest.raises(Exception) as exc_info:
        memories.add(content="x", tenant_id="t1", project_id="p1")
    assert recorder.attempts == 1
    assert exc_info.value.status_code == 400  # type: ignore[attr-defined]


def test_no_retry_on_422() -> None:
    """Validation errors (422) surface immediately, no retry."""
    recorder = Recorder([httpx.Response(422, json={"error": {"message": "invalid", "code": "validation"}})])
    memories = _sync_memories(recorder)
    with pytest.raises(MemraValidationError):
        memories.add(content="x", tenant_id="t1", project_id="p1")
    assert recorder.attempts == 1


def test_max_retries_zero_disables_retry() -> None:
    """max_retries=0 disables retrying entirely."""
    recorder = Recorder([RATE_LIMITED])
    memories = _sync_memories(recorder, max_retries=0)
    with pytest.raises(MemraQuotaError):
        memories.add(content="x", tenant_id="t1", project_id="p1")
    assert recorder.attempts == 1


def test_retries_exhausted_returns_last_response() -> None:
    """After max_retries attempts the final error response is raised."""
    recorder = Recorder([RATE_LIMITED, RATE_LIMITED, RATE_LIMITED, RATE_LIMITED])
    memories = _sync_memories(recorder, max_retries=3)
    with pytest.raises(MemraQuotaError):
        memories.add(content="x", tenant_id="t1", project_id="p1")
    assert recorder.attempts == 4  # 1 initial + 3 retries


def test_network_error_retried() -> None:
    """Transient network errors (connection refused) are retried."""
    recorder = Recorder([httpx.ConnectError("connection refused"), httpx.Response(201, json=MEMORY_JSON)])
    memories = _sync_memories(recorder)
    mem = memories.add(content="x", tenant_id="t1", project_id="p1")
    assert mem.id == "mem_test123"
    assert recorder.attempts == 2


def test_timeout_not_retried() -> None:
    """Timeouts surface immediately and are never retried."""
    recorder = Recorder([httpx.ConnectTimeout("timed out"), httpx.Response(201, json=MEMORY_JSON)])
    memories = _sync_memories(recorder)
    with pytest.raises(httpx.ConnectTimeout):
        memories.add(content="x", tenant_id="t1", project_id="p1")
    assert recorder.attempts == 1


# ---------------------------------------------------------------------------
# Delay computation (mirrors the TS retryDelayMs)
# ---------------------------------------------------------------------------


def test_retry_after_header_honored() -> None:
    """429 with Retry-After: 2 waits 2 seconds."""
    resp = httpx.Response(429, headers={"Retry-After": "2"})
    assert _retry_delay_seconds(0, resp) == 2.0


def test_retry_after_capped_at_5000ms() -> None:
    """Retry-After beyond the 5000ms cap is clamped."""
    resp = httpx.Response(429, headers={"Retry-After": "999"})
    assert _retry_delay_seconds(0, resp) == 5.0


def test_invalid_retry_after_falls_back_to_jitter() -> None:
    """Unparseable Retry-After falls back to jittered backoff."""
    resp = httpx.Response(429, headers={"Retry-After": "not-a-number"})
    delay = _retry_delay_seconds(0, resp)
    assert 0 <= delay <= 0.201  # min(200 * 2^0, 5000) = 200ms + inclusive bound


def test_jitter_backoff_capped_at_5000ms() -> None:
    """Exponential backoff never exceeds 5000ms even at high attempts."""
    for attempt in range(10):
        assert 0 <= _retry_delay_seconds(attempt) <= 5.001


# ---------------------------------------------------------------------------
# Async retry behavior
# ---------------------------------------------------------------------------


async def test_async_retries_429_then_succeeds() -> None:
    """Async: a 429 is retried and the eventual 201 is returned."""
    recorder = Recorder([RATE_LIMITED, httpx.Response(201, json=MEMORY_JSON)])
    memories = _async_memories(recorder)
    mem = await memories.add(content="x", tenant_id="t1", project_id="p1")
    assert mem.id == "mem_test123"
    assert recorder.attempts == 2


async def test_async_idempotency_key_constant_across_retries() -> None:
    """Async: the Idempotency-Key stays constant across retries."""
    recorder = Recorder([RATE_LIMITED, RATE_LIMITED, httpx.Response(201, json=MEMORY_JSON)])
    memories = _async_memories(recorder)
    await memories.add(content="x", tenant_id="t1", project_id="p1")
    assert recorder.attempts == 3
    assert len(set(recorder.idempotency_keys)) == 1
    uuid.UUID(recorder.idempotency_keys[0])


async def test_async_no_retry_on_400() -> None:
    """Async: 400 responses are not retried."""
    recorder = Recorder([httpx.Response(400, json={"error": {"message": "bad", "code": "bad_request"}})])
    memories = _async_memories(recorder)
    with pytest.raises(Exception) as exc_info:
        await memories.add(content="x", tenant_id="t1", project_id="p1")
    assert recorder.attempts == 1
    assert exc_info.value.status_code == 400  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Client wiring
# ---------------------------------------------------------------------------


def test_sync_client_uses_retry_transport() -> None:
    """MemraClient wires a RetryTransport with the configured max_retries."""
    client = MemraClient(api_key="test_key", max_retries=2)
    transport = client._http._transport
    assert isinstance(transport, RetryTransport)
    assert transport._max_retries == 2
    client.close()


def test_sync_client_default_max_retries_is_3() -> None:
    """MemraClient defaults to max_retries=3."""
    client = MemraClient(api_key="test_key")
    assert client._http._transport._max_retries == 3  # type: ignore[attr-defined]
    client.close()


async def test_async_client_uses_retry_transport() -> None:
    """AsyncMemraClient wires an AsyncRetryTransport with the configured max_retries."""
    client = AsyncMemraClient(api_key="test_key", max_retries=0)
    transport = client._http._transport
    assert isinstance(transport, AsyncRetryTransport)
    assert transport._max_retries == 0
    await client.aclose()
