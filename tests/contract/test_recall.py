"""Contract tests: Python SDK <-> live Memra API.

Asserts the request/response shapes for add, recall, supersede, batch.
Tests SKIP when MEMRA_CONTRACT_API_KEY + MEMRA_CONTRACT_PROJECT_ID are not
set (so unconfigured environments stay green).
"""

from __future__ import annotations

from memra import MemraClient

from .conftest import requires_contract_env


pytestmark = requires_contract_env


def _cleanup(client: MemraClient, tenant_id: str) -> None:
    try:
        client.memories.delete_tenant(tenant_id=tenant_id)
    except Exception:
        # Best-effort cleanup; don't let teardown mask real test failures.
        pass


def test_add_returns_documented_fields(
    contract_client: MemraClient, contract_tenant_id: str, contract_project_id: str
) -> None:
    try:
        memory = contract_client.memories.add(
            content="contract test: user likes espresso",
            tenant_id=contract_tenant_id,
            project_id=contract_project_id,
            type="preference",
            importance=5,
        )
        assert memory.id.startswith("mem_") or len(memory.id) > 0
        assert memory.tenant_id == contract_tenant_id
        assert memory.project_id == contract_project_id
        assert memory.type == "preference"
        assert isinstance(memory.created_at, str) and memory.created_at
        assert isinstance(memory.updated_at, str) and memory.updated_at
        # Pydantic model validation above already guards shape drift;
        # extra unknown fields on the server are allowed, missing ones raise.
    finally:
        _cleanup(contract_client, contract_tenant_id)


def test_recall_returns_data_meta_estimated_tokens(
    contract_client: MemraClient, contract_tenant_id: str, contract_project_id: str
) -> None:
    try:
        contract_client.memories.add(
            content="contract test: favorite editor is neovim",
            tenant_id=contract_tenant_id,
            project_id=contract_project_id,
            type="preference",
            importance=6,
        )
        result = contract_client.memories.recall(
            query="editor preference",
            tenant_id=contract_tenant_id,
            project_id=contract_project_id,
            limit=5,
        )
        # RecallResult validates {data, meta, estimated_tokens}.
        assert isinstance(result.data, list)
        # Verify SDK accepts the renamed min_importance kwarg (76-05 fix).
        filtered = contract_client.memories.recall(
            query="editor preference",
            tenant_id=contract_tenant_id,
            project_id=contract_project_id,
            limit=5,
            min_importance=1,
        )
        assert isinstance(filtered.data, list)
        assert result.meta.total_candidates >= 0
        assert result.meta.returned == len(result.data)
        assert isinstance(result.meta.query_cached, bool)
        assert isinstance(result.meta.response_cached, bool)
        # Contract (76-03): estimated_tokens is int | None — the SDK must
        # parse it as either an int or None. Rejecting any other type (str,
        # float, missing-when-required-field) is the drift signal.
        assert result.estimated_tokens is None or (
            isinstance(result.estimated_tokens, int) and result.estimated_tokens >= 0
        ), (
            f"estimated_tokens must be int|None, got "
            f"{type(result.estimated_tokens).__name__}={result.estimated_tokens!r}"
        )
    finally:
        _cleanup(contract_client, contract_tenant_id)


def test_batch_returns_per_item_results(
    contract_client: MemraClient, contract_tenant_id: str, contract_project_id: str
) -> None:
    try:
        result = contract_client.memories.batch([
            {
                "content": "contract batch item 1",
                "tenant_id": contract_tenant_id,
                "project_id": contract_project_id,
                "type": "fact",
            },
            {
                "content": "contract batch item 2",
                "tenant_id": contract_tenant_id,
                "project_id": contract_project_id,
                "type": "fact",
            },
        ])
        # Shape: {total, created, duplicates, errors, results:[{index,status,memory?,error?}]}
        assert result.total == 2
        assert result.created + result.duplicates + result.errors == 2
        assert len(result.results) == 2
        for item in result.results:
            assert item.index in (0, 1)
            assert item.status in {"created", "duplicate", "error", "timeout", "not_attempted"}
    finally:
        _cleanup(contract_client, contract_tenant_id)


def test_supersede_sets_superseded_by_on_old_record(
    contract_client: MemraClient, contract_tenant_id: str, contract_project_id: str
) -> None:
    """Contract: POST /memories/{id}/supersede returns 201 + new memory;
    GET on old id shows status=superseded with superseded_by set.
    """
    try:
        old = contract_client.memories.add(
            content="old fact: user uses vim",
            tenant_id=contract_tenant_id,
            project_id=contract_project_id,
            type="fact",
            importance=5,
        )
        result = contract_client.memories.supersede(old.id, "new fact: user uses neovim")
        assert result.id  # server returned the newly created memory
        # Re-fetch the old record and assert supersession landed.
        refetched = contract_client.memories.get(old.id)
        assert refetched.status == "superseded"
        assert refetched.superseded_by is not None
    finally:
        _cleanup(contract_client, contract_tenant_id)
