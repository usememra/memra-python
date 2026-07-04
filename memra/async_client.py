from __future__ import annotations

from typing import Any

import httpx

from memra._retry import AsyncRetryTransport
from memra.resources.entities import AsyncEntityResource
from memra.resources.privacy import AsyncPrivacyResource
from memra.resources.memories import AsyncMemoryResource
from memra.resources.projects import AsyncProjectResource
from memra.resources.usage import AsyncUsageResource


class AsyncMemraClient:
    """Asynchronous Memra API client.

    Usage::

        async with AsyncMemraClient(api_key="memra_live_xxx") as client:
            memory = await client.memories.add(
                content="User prefers Python",
                tenant_id="user_123",
                project_id="my-project",
            )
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

        self._http = httpx.AsyncClient(
            base_url=base_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            timeout=timeout,
            transport=AsyncRetryTransport(httpx.AsyncHTTPTransport(), max_retries=max_retries),
        )

        self.memories = AsyncMemoryResource(self._http)
        self.entities = AsyncEntityResource(self._http)
        self.projects = AsyncProjectResource(self._http)
        self.privacy = AsyncPrivacyResource(self._http)
        self.usage = AsyncUsageResource(self._http)

    async def aclose(self) -> None:
        """Close the underlying async HTTP client."""
        await self._http.aclose()

    async def __aenter__(self) -> AsyncMemraClient:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.aclose()
