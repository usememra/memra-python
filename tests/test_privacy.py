"""Tests for privacy operations (export and erasure)."""

from __future__ import annotations

from memra import ErasureRequest, ExportData, MemraClient


def test_export(mock_client: MemraClient) -> None:
    """export() returns ExportData with account, projects, memories."""
    data = mock_client.privacy.export()
    assert isinstance(data, ExportData)
    assert data.account.id == "acc_123"
    assert data.account.email == "test@example.com"
    assert data.account.tier == "dev"
    assert len(data.projects) == 1
    assert len(data.memories) == 1
    assert data.format_version == "1.0"


def test_create_erasure_request(mock_client: MemraClient) -> None:
    """create_erasure_request() returns ErasureRequest (unwrapped from data key)."""
    req = mock_client.privacy.create_erasure_request("mem_test123")
    assert isinstance(req, ErasureRequest)
    assert req.request_id == "er_abc123"
    assert req.memory_id == "mem_test123"
    assert req.status == "pending"
    assert req.message == "Erasure scheduled"


def test_get_erasure_request(mock_client: MemraClient) -> None:
    """get_erasure_request() returns ErasureRequest."""
    req = mock_client.privacy.get_erasure_request("mem_test123")
    assert isinstance(req, ErasureRequest)
    assert req.request_id == "er_abc123"
    assert req.status == "pending"


def test_namespace_export(mock_client: MemraClient) -> None:
    """namespace_export() returns ExportData for a tenant."""
    data = mock_client.privacy.namespace_export("tenant_test")
    assert isinstance(data, ExportData)
    assert data.account.id == "acc_123"
    assert data.format_version == "1.0"


def test_namespace_export_with_project(mock_client: MemraClient) -> None:
    """namespace_export() passes project_id as query param."""
    data = mock_client.privacy.namespace_export("tenant_test", project_id="proj_1")
    assert isinstance(data, ExportData)
    assert data.account.id == "acc_123"
