from __future__ import annotations

from memra._base_resource import AsyncResource, SyncResource
from memra.models import Usage


class UsageResource(SyncResource):
    """Synchronous usage operations."""

    def get(self) -> Usage:
        """Get current account usage."""
        resp = self._get("/usage")
        return Usage.model_validate(resp.json())


class AsyncUsageResource(AsyncResource):
    """Asynchronous usage operations."""

    async def get(self) -> Usage:
        """Get current account usage."""
        resp = await self._get("/usage")
        return Usage.model_validate(resp.json())
