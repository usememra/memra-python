"""Retry + idempotency transport layer.

Mirrors the TypeScript SDK retry decider (sdks/typescript/src/client.ts),
which mirrors the PHP SDK:

- Retries 429/500/502/503/504 and transient network errors.
- Timeouts surface immediately (never retried).
- For 429: honors the Retry-After header (seconds, capped at 5000ms).
- Otherwise: exponential backoff with full jitter, min(200 * 2^attempt, 5000)ms.
- Mutating requests (POST/PUT/PATCH) get an auto-generated Idempotency-Key
  header (uuid4), generated once per logical request and reused across its
  retries so the server can safely dedupe a resent request.
"""

from __future__ import annotations

import asyncio
import math
import random
import time
import uuid

import httpx

# Status codes that are safe to retry (matches the PHP SDK retry decider).
RETRYABLE_STATUSES = (429, 500, 502, 503, 504)

# HTTP methods that receive an auto-generated Idempotency-Key header.
MUTATING_METHODS = ("POST", "PUT", "PATCH")

# Maximum delay between attempts, in milliseconds.
_MAX_DELAY_MS = 5000


def _retry_delay_seconds(attempt: int, response: httpx.Response | None = None) -> float:
    """Compute the delay before the next retry attempt, in seconds.

    For 429: honors the Retry-After header (seconds, capped at 5000ms).
    Otherwise: exponential backoff with full jitter, min(200 * 2^attempt, 5000).
    """
    if response is not None and response.status_code == 429:
        retry_after = response.headers.get("Retry-After")
        if retry_after is not None and retry_after != "":
            try:
                seconds = float(retry_after)
            except ValueError:
                seconds = math.nan
            if math.isfinite(seconds) and seconds >= 0:
                return min(seconds * 1000.0, _MAX_DELAY_MS) / 1000.0
    max_delay_ms = min(200 * 2**attempt, _MAX_DELAY_MS)
    return math.floor(random.random() * (max_delay_ms + 1)) / 1000.0


def _ensure_idempotency_key(request: httpx.Request) -> None:
    """Attach an Idempotency-Key to mutating requests.

    Generated once per logical request so it stays constant across retries --
    the server can then safely dedupe a resent POST after a network error / 5xx.
    """
    if request.method in MUTATING_METHODS and "Idempotency-Key" not in request.headers:
        request.headers["Idempotency-Key"] = str(uuid.uuid4())


class RetryTransport(httpx.BaseTransport):
    """Synchronous transport wrapper adding retries + Idempotency-Key."""

    def __init__(self, wrapped: httpx.BaseTransport, max_retries: int = 3) -> None:
        self._wrapped = wrapped
        self._max_retries = max_retries

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        _ensure_idempotency_key(request)

        attempt = 0
        while True:
            try:
                response = self._wrapped.handle_request(request)
            except httpx.TimeoutException:
                # Timeouts surface immediately (matches the TS SDK, where only
                # the SDK's own abort is non-retryable).
                raise
            except httpx.TransportError:
                # Transient network errors (DNS failure, connection refused)
                # are retried.
                if attempt >= self._max_retries:
                    raise
                time.sleep(_retry_delay_seconds(attempt))
                attempt += 1
                continue

            if attempt < self._max_retries and response.status_code in RETRYABLE_STATUSES:
                delay = _retry_delay_seconds(attempt, response)
                response.close()
                time.sleep(delay)
                attempt += 1
                continue

            return response

    def close(self) -> None:
        self._wrapped.close()


class AsyncRetryTransport(httpx.AsyncBaseTransport):
    """Asynchronous transport wrapper adding retries + Idempotency-Key."""

    def __init__(self, wrapped: httpx.AsyncBaseTransport, max_retries: int = 3) -> None:
        self._wrapped = wrapped
        self._max_retries = max_retries

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        _ensure_idempotency_key(request)

        attempt = 0
        while True:
            try:
                response = await self._wrapped.handle_async_request(request)
            except httpx.TimeoutException:
                raise
            except httpx.TransportError:
                if attempt >= self._max_retries:
                    raise
                await asyncio.sleep(_retry_delay_seconds(attempt))
                attempt += 1
                continue

            if attempt < self._max_retries and response.status_code in RETRYABLE_STATUSES:
                delay = _retry_delay_seconds(attempt, response)
                await response.aclose()
                await asyncio.sleep(delay)
                attempt += 1
                continue

            return response

    async def aclose(self) -> None:
        await self._wrapped.aclose()
