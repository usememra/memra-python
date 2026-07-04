from __future__ import annotations

from memra._base_resource import AsyncResource, SyncResource
from memra.models import ErasureRequest, ExportData


class PrivacyResource(SyncResource):
    """Synchronous privacy operations (export and erasure)."""

    def export(self) -> ExportData:
        """Export all account data."""
        resp = self._get("/export")
        return ExportData.model_validate(resp.json())

    def create_erasure_request(self, memory_id: str) -> ErasureRequest:
        """Create an erasure request for a memory."""
        resp = self._post(f"/memories/{memory_id}/erasure-request")
        data = resp.json()
        # API wraps erasure response in a "data" key
        return ErasureRequest.model_validate(data.get("data", data))

    def get_erasure_request(self, memory_id: str) -> ErasureRequest:
        """Get the status of an erasure request for a memory."""
        resp = self._get(f"/memories/{memory_id}/erasure-request")
        data = resp.json()
        return ErasureRequest.model_validate(data.get("data", data))

    def namespace_export(self, tenant_id: str, project_id: str | None = None) -> ExportData:
        """Export namespace data for a specific tenant."""
        params: dict[str, str] = {}
        if project_id is not None:
            params["project_id"] = project_id
        resp = self._get(f"/namespaces/{tenant_id}/data-export", params=params or None)
        return ExportData.model_validate(resp.json())


class AsyncPrivacyResource(AsyncResource):
    """Asynchronous privacy operations (export and erasure)."""

    async def export(self) -> ExportData:
        """Export all account data."""
        resp = await self._get("/export")
        return ExportData.model_validate(resp.json())

    async def create_erasure_request(self, memory_id: str) -> ErasureRequest:
        """Create an erasure request for a memory."""
        resp = await self._post(f"/memories/{memory_id}/erasure-request")
        data = resp.json()
        return ErasureRequest.model_validate(data.get("data", data))

    async def get_erasure_request(self, memory_id: str) -> ErasureRequest:
        """Get the status of an erasure request for a memory."""
        resp = await self._get(f"/memories/{memory_id}/erasure-request")
        data = resp.json()
        return ErasureRequest.model_validate(data.get("data", data))

    async def namespace_export(self, tenant_id: str, project_id: str | None = None) -> ExportData:
        """Export namespace data for a specific tenant."""
        params: dict[str, str] = {}
        if project_id is not None:
            params["project_id"] = project_id
        resp = await self._get(f"/namespaces/{tenant_id}/data-export", params=params or None)
        return ExportData.model_validate(resp.json())
