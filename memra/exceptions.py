from __future__ import annotations

from typing import Any

import httpx


class MemraError(Exception):
    """Base exception for all Memra SDK errors."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        body: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.body = body


class MemraAuthError(MemraError):
    """Raised on 401 Unauthorized responses."""


class MemraNotFoundError(MemraError):
    """Raised on 404 Not Found responses."""


class MemraQuotaError(MemraError):
    """Raised on 429 Too Many Requests responses."""


class MemraValidationError(MemraError):
    """Raised on 422 Unprocessable Entity responses."""


class MemraServerError(MemraError):
    """Raised on 5xx server error responses."""


def _raise_for_status(response: httpx.Response) -> None:
    """Map HTTP error responses to typed MemraError subclasses.

    Does nothing for successful responses (2xx). Handles 204 No Content
    by returning early without parsing JSON.
    """
    if response.status_code == 204:
        return

    if response.is_success:
        return

    # Try to parse JSON error body
    body: dict[str, Any] = {}
    content_type = response.headers.get("content-type", "")
    if content_type.startswith("application/json"):
        try:
            body = response.json()
        except Exception:
            pass

    # Extract error message from API error format
    error_data = body.get("error", {})
    if isinstance(error_data, dict):
        msg = error_data.get("message", response.reason_phrase or "Unknown error")
    else:
        msg = response.reason_phrase or "Unknown error"

    status = response.status_code

    if status == 401:
        raise MemraAuthError(msg, status, body)
    elif status == 404:
        raise MemraNotFoundError(msg, status, body)
    elif status == 422:
        raise MemraValidationError(msg, status, body)
    elif status == 429:
        raise MemraQuotaError(msg, status, body)
    elif status >= 500:
        raise MemraServerError(msg, status, body)
    else:
        raise MemraError(msg, status, body)
