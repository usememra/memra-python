from __future__ import annotations

from urllib.parse import quote

from memra._base_resource import AsyncResource, SyncResource
from memra._types import _filter_none
from memra.models import EntityList, EntityMemories


class EntityResource(SyncResource):
    """Synchronous entity graph operations (v4.5.0)."""

    def list(
        self,
        *,
        tenant_id: str,
        project_id: str,
        entity_type: str | None = None,
        limit: int | None = None,
    ) -> EntityList:
        """List entities known for a namespace, most-mentioned first.

        PII entities appear under their stable IDs (never raw values).
        """
        params = _filter_none({
            "tenant_id": tenant_id,
            "project_id": project_id,
            "entity_type": entity_type,
            "limit": limit,
        })
        resp = self._get("/entities", params=params)
        return EntityList.model_validate(resp.json())

    def memories(
        self,
        name: str,
        *,
        tenant_id: str,
        project_id: str,
        limit: int | None = None,
    ) -> EntityMemories:
        """List memories mentioning an entity.

        Returns metadata only (no content) -- fetch full content via
        ``client.memories.get(id)``.
        """
        params = _filter_none({
            "tenant_id": tenant_id,
            "project_id": project_id,
            "limit": limit,
        })
        resp = self._get(f"/entities/{quote(name, safe='')}/memories", params=params)
        return EntityMemories.model_validate(resp.json())


class AsyncEntityResource(AsyncResource):
    """Asynchronous entity graph operations (v4.5.0)."""

    async def list(
        self,
        *,
        tenant_id: str,
        project_id: str,
        entity_type: str | None = None,
        limit: int | None = None,
    ) -> EntityList:
        """List entities known for a namespace, most-mentioned first."""
        params = _filter_none({
            "tenant_id": tenant_id,
            "project_id": project_id,
            "entity_type": entity_type,
            "limit": limit,
        })
        resp = await self._get("/entities", params=params)
        return EntityList.model_validate(resp.json())

    async def memories(
        self,
        name: str,
        *,
        tenant_id: str,
        project_id: str,
        limit: int | None = None,
    ) -> EntityMemories:
        """List memories mentioning an entity (metadata only, no content)."""
        params = _filter_none({
            "tenant_id": tenant_id,
            "project_id": project_id,
            "limit": limit,
        })
        resp = await self._get(f"/entities/{quote(name, safe='')}/memories", params=params)
        return EntityMemories.model_validate(resp.json())
