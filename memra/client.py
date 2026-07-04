from __future__ import annotations

from typing import Any

import httpx

from memra._retry import RetryTransport
from memra.resources.entities import EntityResource
from memra.resources.privacy import PrivacyResource
from memra.resources.memories import MemoryResource
from memra.resources.projects import ProjectResource
from memra.resources.usage import UsageResource


class MemraClient:
    """Synchronous Memra API client.

    Usage::

        client = MemraClient(api_key="memra_live_xxx")
        memory = client.memories.add(
            content="User prefers Python",
            tenant_id="user_123",
            project_id="my-project",
        )
        client.close()

    Or as a context manager::

        with MemraClient(api_key="memra_live_xxx") as client:
            memory = client.memories.add(...)
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://usememra.com/api/v1",
        timeout: float = 10.0,
        max_retries: int = 3,
    ) -> None:
        # Strip trailing slash to avoid double-slash issues (pitfall 2)
        base_url = base_url.rstrip("/")

        self._http = httpx.Client(
            base_url=base_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            timeout=timeout,
            transport=RetryTransport(httpx.HTTPTransport(), max_retries=max_retries),
        )

        self.memories = MemoryResource(self._http)
        self.entities = EntityResource(self._http)
        self.projects = ProjectResource(self._http)
        self.privacy = PrivacyResource(self._http)
        self.usage = UsageResource(self._http)

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._http.close()

    def __enter__(self) -> MemraClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
