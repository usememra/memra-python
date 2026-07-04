from __future__ import annotations

from typing import Any

from memra._base_resource import AsyncResource, SyncResource
from memra._types import _filter_none
from memra.models import (
    BatchResult,
    BulkDeleteResult,
    FeedbackResult,
    Memory,
    MemoryHealth,
    MemoryList,
    PromotionResult,
    RecallResult,
)


class MemoryResource(SyncResource):
    """Synchronous memory operations."""

    def add(
        self,
        content: str,
        tenant_id: str,
        project_id: str,
        *,
        type: str | None = None,
        importance: int | None = None,
        tags: list[str] | None = None,
        source: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Memory:
        """Create a new memory."""
        body = _filter_none({
            "content": content,
            "tenant_id": tenant_id,
            "project_id": project_id,
            "type": type,
            "importance": importance,
            "tags": tags,
            "source": source,
            "metadata": metadata,
        })
        resp = self._post("/memories", json=body)
        return Memory.model_validate(resp.json())

    def list(
        self,
        *,
        tenant_id: str | None = None,
        project_id: str | None = None,
        type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> MemoryList:
        """List memories with optional filters."""
        params = _filter_none({
            "tenant_id": tenant_id,
            "project_id": project_id,
            "type": type,
            "limit": limit,
            "offset": offset,
        })
        resp = self._get("/memories", params=params)
        return MemoryList.model_validate(resp.json())

    def get(self, memory_id: str) -> Memory:
        """Get a single memory by ID."""
        resp = self._get(f"/memories/{memory_id}")
        return Memory.model_validate(resp.json())

    def update(
        self,
        memory_id: str,
        *,
        content: str | None = None,
        importance: int | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Memory:
        """Update an existing memory."""
        body = _filter_none({
            "content": content,
            "importance": importance,
            "tags": tags,
            "metadata": metadata,
        })
        resp = self._patch(f"/memories/{memory_id}", json=body)
        return Memory.model_validate(resp.json())

    def delete(self, memory_id: str) -> None:
        """Delete a single memory. Returns None (204 No Content)."""
        self._delete(f"/memories/{memory_id}")

    def delete_tenant(
        self,
        *,
        tenant_id: str,
        project_id: str | None = None,
    ) -> BulkDeleteResult:
        """Bulk delete all memories for a tenant."""
        params = _filter_none({
            "tenant_id": tenant_id,
            "project_id": project_id,
        })
        resp = self._delete("/memories", params=params)
        return BulkDeleteResult.model_validate(resp.json())

    def batch(self, memories: list[dict[str, Any]]) -> BatchResult:
        """Create multiple memories in a single request (up to 100)."""
        resp = self._post("/memories/batch", json={"memories": memories})
        return BatchResult.model_validate(resp.json())

    def recall(
        self,
        query: str,
        tenant_id: str,
        project_id: str,
        *,
        limit: int = 10,
        type: str | None = None,
        min_importance: int | None = None,
        scoring: str | None = None,
        rerank: bool = True,
        wait_for_revision: int | None = None,
        max_tokens: int | None = None,
        not_tags: list[str] | None = None,
        since: str | None = None,
        until: str | None = None,
        used_ids: list[str] | None = None,
    ) -> RecallResult:
        """Semantic search for memories.

        v4.5.0 parameters:

        - ``wait_for_revision``: block until the write with this revision
          token (returned by add/update) is indexed -- read-your-writes.
        - ``max_tokens``: token-budget recall; results are trimmed to fit
          and ``meta.token_budget`` / ``meta.tokens_used`` are populated.
        - ``not_tags``: exclude memories carrying any of these tags.
        - ``since`` / ``until``: ISO date bounds on memory creation time.
        - ``used_ids``: IDs from the previous recall that were actually
          useful -- feeds the recall-scoring feedback loop (same effect as
          :meth:`feedback`, without the extra round trip).
        """
        body = _filter_none({
            "query": query,
            "tenant_id": tenant_id,
            "project_id": project_id,
            "limit": limit,
            "type": type,
            "min_importance": min_importance,
            "scoring": scoring,
            "rerank": rerank,
            "wait_for_revision": wait_for_revision,
            "max_tokens": max_tokens,
            "not_tags": not_tags,
            "since": since,
            "until": until,
            "used_ids": used_ids,
        })
        resp = self._post("/memories/recall", json=body)
        return RecallResult.model_validate(resp.json())

    def feedback(
        self,
        *,
        tenant_id: str,
        project_id: str,
        memory_ids: list[str],
    ) -> FeedbackResult:
        """Report which recalled memories were actually useful (v4.5.0).

        Boosts future recall scoring for those memories. Alternative:
        pass ``used_ids`` on the next :meth:`recall` call to save a round
        trip.
        """
        body = {
            "tenant_id": tenant_id,
            "project_id": project_id,
            "memory_ids": memory_ids,
        }
        resp = self._post("/memories/feedback", json=body)
        return FeedbackResult.model_validate(resp.json())

    def supersede(
        self,
        memory_id: str,
        content: str,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> Memory:
        """Supersede a memory by posting replacement content; server creates the new memory and links superseded_by on the old record."""
        body = _filter_none({"content": content, "metadata": metadata})
        resp = self._post(f"/memories/{memory_id}/supersede", json=body)
        return Memory.model_validate(resp.json())

    def promote(
        self,
        memory_id: str,
        *,
        target_namespace: str | None = None,
        promoted_by: str | None = None,
    ) -> PromotionResult:
        """Promote a memory from proposed to verified.

        Server returns a promotion-focused projection (not a full Memory).
        """
        body = _filter_none({
            "target_namespace": target_namespace,
            "promoted_by": promoted_by,
        })
        resp = self._post(f"/memories/{memory_id}/promote", json=body)
        return PromotionResult.model_validate(resp.json())

    def refresh(self, memory_id: str) -> MemoryHealth:
        """Reset a memory's staleness score and return updated health."""
        resp = self._post(f"/memories/{memory_id}/refresh", json={})
        return MemoryHealth.model_validate(resp.json())

    def chain(self, memory_id: str) -> list[Memory]:
        """Get the supersession chain for a memory."""
        resp = self._get(f"/memories/{memory_id}/chain")
        data = resp.json()
        if isinstance(data, list):
            return [Memory.model_validate(item) for item in data]
        # Handle wrapped response
        items = data.get("chain", data.get("data", []))
        return [Memory.model_validate(item) for item in items]


class AsyncMemoryResource(AsyncResource):
    """Asynchronous memory operations."""

    async def add(
        self,
        content: str,
        tenant_id: str,
        project_id: str,
        *,
        type: str | None = None,
        importance: int | None = None,
        tags: list[str] | None = None,
        source: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Memory:
        """Create a new memory."""
        body = _filter_none({
            "content": content,
            "tenant_id": tenant_id,
            "project_id": project_id,
            "type": type,
            "importance": importance,
            "tags": tags,
            "source": source,
            "metadata": metadata,
        })
        resp = await self._post("/memories", json=body)
        return Memory.model_validate(resp.json())

    async def list(
        self,
        *,
        tenant_id: str | None = None,
        project_id: str | None = None,
        type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> MemoryList:
        """List memories with optional filters."""
        params = _filter_none({
            "tenant_id": tenant_id,
            "project_id": project_id,
            "type": type,
            "limit": limit,
            "offset": offset,
        })
        resp = await self._get("/memories", params=params)
        return MemoryList.model_validate(resp.json())

    async def get(self, memory_id: str) -> Memory:
        """Get a single memory by ID."""
        resp = await self._get(f"/memories/{memory_id}")
        return Memory.model_validate(resp.json())

    async def update(
        self,
        memory_id: str,
        *,
        content: str | None = None,
        importance: int | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Memory:
        """Update an existing memory."""
        body = _filter_none({
            "content": content,
            "importance": importance,
            "tags": tags,
            "metadata": metadata,
        })
        resp = await self._patch(f"/memories/{memory_id}", json=body)
        return Memory.model_validate(resp.json())

    async def delete(self, memory_id: str) -> None:
        """Delete a single memory. Returns None (204 No Content)."""
        await self._delete(f"/memories/{memory_id}")

    async def delete_tenant(
        self,
        *,
        tenant_id: str,
        project_id: str | None = None,
    ) -> BulkDeleteResult:
        """Bulk delete all memories for a tenant."""
        params = _filter_none({
            "tenant_id": tenant_id,
            "project_id": project_id,
        })
        resp = await self._delete("/memories", params=params)
        return BulkDeleteResult.model_validate(resp.json())

    async def batch(self, memories: list[dict[str, Any]]) -> BatchResult:
        """Create multiple memories in a single request (up to 100)."""
        resp = await self._post("/memories/batch", json={"memories": memories})
        return BatchResult.model_validate(resp.json())

    async def recall(
        self,
        query: str,
        tenant_id: str,
        project_id: str,
        *,
        limit: int = 10,
        type: str | None = None,
        min_importance: int | None = None,
        scoring: str | None = None,
        rerank: bool = True,
        wait_for_revision: int | None = None,
        max_tokens: int | None = None,
        not_tags: list[str] | None = None,
        since: str | None = None,
        until: str | None = None,
        used_ids: list[str] | None = None,
    ) -> RecallResult:
        """Semantic search for memories. See MemoryResource.recall for
        the v4.5.0 parameter docs."""
        body = _filter_none({
            "query": query,
            "tenant_id": tenant_id,
            "project_id": project_id,
            "limit": limit,
            "type": type,
            "min_importance": min_importance,
            "scoring": scoring,
            "rerank": rerank,
            "wait_for_revision": wait_for_revision,
            "max_tokens": max_tokens,
            "not_tags": not_tags,
            "since": since,
            "until": until,
            "used_ids": used_ids,
        })
        resp = await self._post("/memories/recall", json=body)
        return RecallResult.model_validate(resp.json())

    async def feedback(
        self,
        *,
        tenant_id: str,
        project_id: str,
        memory_ids: list[str],
    ) -> FeedbackResult:
        """Report which recalled memories were actually useful (v4.5.0)."""
        body = {
            "tenant_id": tenant_id,
            "project_id": project_id,
            "memory_ids": memory_ids,
        }
        resp = await self._post("/memories/feedback", json=body)
        return FeedbackResult.model_validate(resp.json())

    async def supersede(
        self,
        memory_id: str,
        content: str,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> Memory:
        """Supersede a memory by posting replacement content; server creates the new memory and links superseded_by on the old record."""
        body = _filter_none({"content": content, "metadata": metadata})
        resp = await self._post(f"/memories/{memory_id}/supersede", json=body)
        return Memory.model_validate(resp.json())

    async def promote(
        self,
        memory_id: str,
        *,
        target_namespace: str | None = None,
        promoted_by: str | None = None,
    ) -> PromotionResult:
        """Promote a memory from proposed to verified."""
        body = _filter_none({
            "target_namespace": target_namespace,
            "promoted_by": promoted_by,
        })
        resp = await self._post(f"/memories/{memory_id}/promote", json=body)
        return PromotionResult.model_validate(resp.json())

    async def refresh(self, memory_id: str) -> MemoryHealth:
        """Reset a memory's staleness score and return updated health."""
        resp = await self._post(f"/memories/{memory_id}/refresh", json={})
        return MemoryHealth.model_validate(resp.json())

    async def chain(self, memory_id: str) -> list[Memory]:
        """Get the supersession chain for a memory."""
        resp = await self._get(f"/memories/{memory_id}/chain")
        data = resp.json()
        if isinstance(data, list):
            return [Memory.model_validate(item) for item in data]
        items = data.get("chain", data.get("data", []))
        return [Memory.model_validate(item) for item in items]
