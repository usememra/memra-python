from __future__ import annotations

from memra._base_resource import AsyncResource, SyncResource
from memra._types import _filter_none
from memra.models import Project, ProjectList


class ProjectResource(SyncResource):
    """Synchronous project operations."""

    def create(self, name: str, *, description: str | None = None) -> Project:
        """Create a new project."""
        body = _filter_none({
            "name": name,
            "description": description,
        })
        resp = self._post("/projects", json=body)
        return Project.model_validate(resp.json())

    def list(self, *, limit: int = 20, offset: int = 0) -> ProjectList:
        """List all projects."""
        resp = self._get("/projects", params={"limit": limit, "offset": offset})
        return ProjectList.model_validate(resp.json())

    def get(self, project_id: str) -> Project:
        """Get a single project by ID."""
        resp = self._get(f"/projects/{project_id}")
        return Project.model_validate(resp.json())

    def delete(self, project_id: str) -> None:
        """Delete a project. Returns None (204 No Content)."""
        self._delete(f"/projects/{project_id}")


class AsyncProjectResource(AsyncResource):
    """Asynchronous project operations."""

    async def create(self, name: str, *, description: str | None = None) -> Project:
        """Create a new project."""
        body = _filter_none({
            "name": name,
            "description": description,
        })
        resp = await self._post("/projects", json=body)
        return Project.model_validate(resp.json())

    async def list(self, *, limit: int = 20, offset: int = 0) -> ProjectList:
        """List all projects."""
        resp = await self._get("/projects", params={"limit": limit, "offset": offset})
        return ProjectList.model_validate(resp.json())

    async def get(self, project_id: str) -> Project:
        """Get a single project by ID."""
        resp = await self._get(f"/projects/{project_id}")
        return Project.model_validate(resp.json())

    async def delete(self, project_id: str) -> None:
        """Delete a project. Returns None (204 No Content)."""
        await self._delete(f"/projects/{project_id}")
