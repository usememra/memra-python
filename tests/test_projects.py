"""Tests for project CRUD operations."""

from __future__ import annotations

from memra import MemraClient, Project, ProjectList


def test_create_project(mock_client: MemraClient) -> None:
    """create() returns a Project."""
    proj = mock_client.projects.create("Test Project", description="A test project")
    assert isinstance(proj, Project)
    assert proj.id == "proj_test"
    assert proj.name == "Test Project"
    assert proj.description == "A test project"
    assert proj.memory_count == 10


def test_list_projects(mock_client: MemraClient) -> None:
    """list() returns a ProjectList."""
    result = mock_client.projects.list()
    assert isinstance(result, ProjectList)
    assert len(result.projects) == 1
    assert result.total == 1
    assert result.has_more is False


def test_get_project(mock_client: MemraClient) -> None:
    """get() returns a Project by ID."""
    proj = mock_client.projects.get("proj_test")
    assert isinstance(proj, Project)
    assert proj.id == "proj_test"


def test_delete_project(mock_client: MemraClient) -> None:
    """delete() returns None (204 No Content)."""
    result = mock_client.projects.delete("proj_test")
    assert result is None
