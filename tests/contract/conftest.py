"""Contract test fixtures.

These tests talk to a real Memra API (staging or production). They are
skipped automatically when `MEMRA_CONTRACT_API_KEY` is absent so local
`pytest` runs and PRs without the secret wired still pass.

Required env:
- MEMRA_CONTRACT_API_KEY: a valid API key for the target env.
- MEMRA_CONTRACT_PROJECT_ID: an existing project id in that account.

Optional env:
- MEMRA_CONTRACT_BASE_URL: defaults to https://usememra.com/api/v1.
"""

from __future__ import annotations

import os
import uuid

import pytest

from memra import MemraClient

CONTRACT_BASE_URL = os.getenv("MEMRA_CONTRACT_BASE_URL") or "https://usememra.com/api/v1"
CONTRACT_API_KEY = os.getenv("MEMRA_CONTRACT_API_KEY")
CONTRACT_PROJECT_ID = os.getenv("MEMRA_CONTRACT_PROJECT_ID")

requires_contract_env = pytest.mark.skipif(
    not CONTRACT_API_KEY or not CONTRACT_PROJECT_ID,
    reason="MEMRA_CONTRACT_API_KEY and MEMRA_CONTRACT_PROJECT_ID must be set",
)


@pytest.fixture(scope="session")
def contract_client() -> MemraClient:
    return MemraClient(api_key=CONTRACT_API_KEY or "missing", base_url=CONTRACT_BASE_URL)


@pytest.fixture
def contract_tenant_id() -> str:
    # Unique per test run — lets teardown purge this tenant only.
    return f"contract_ci_{uuid.uuid4().hex[:12]}"


@pytest.fixture
def contract_project_id() -> str:
    return CONTRACT_PROJECT_ID or "missing"
