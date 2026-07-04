from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class MemoryConflict(BaseModel):
    """Potential contradiction surfaced on single memory create (v4.5.0).

    When a new memory contradicts existing knowledge, the write response
    carries a list of these so the agent can supersede the stale record.
    """

    memory_id: str
    preview: str
    confidence: float


class Memory(BaseModel):
    """Full memory object returned by add, get, update endpoints.

    Write responses (v4.5.0+) also include:

    - ``revision``: monotonically increasing read-your-writes token. Pass it
      to ``recall(wait_for_revision=...)`` to block until this write is
      indexed and searchable.
    - ``embedding_status``: ``"pending" | "complete" | "failed"`` (embeddings
      are generated asynchronously).
    - ``conflicts``: on single create only, a list of :class:`MemoryConflict`
      items the new content contradicts (empty when none detected).
    """

    id: str
    content: str | None = None
    tenant_id: str
    project_id: str
    type: str
    importance: int = 5
    tags: list[str] = Field(default_factory=list)
    source: str | None = None
    metadata: dict[str, Any] | None = None
    embedding_status: str = "pending"
    revision: int | None = None
    conflicts: list[MemoryConflict] | None = None
    expires_at: str | None = None
    confidence: float = 1.0
    staleness_score: int = 0
    last_accessed_at: str | None = None
    status: str = "active"
    superseded_by: str | None = None
    ttl_days: int | None = None
    soft_ttl_days: int | None = None
    created_at: str
    updated_at: str


class MemoryListItem(BaseModel):
    """Memory metadata returned by list endpoint (no content field)."""

    id: str
    tenant_id: str
    project_id: str
    type: str
    importance: int = 5
    tags: list[str] = Field(default_factory=list)
    source: str | None = None
    metadata: dict[str, Any] | None = None
    embedding_status: str = "pending"
    revision: int | None = None
    expires_at: str | None = None
    confidence: float = 1.0
    staleness_score: int = 0
    last_accessed_at: str | None = None
    status: str = "active"
    superseded_by: str | None = None
    ttl_days: int | None = None
    soft_ttl_days: int | None = None
    created_at: str
    updated_at: str


class MemoryList(BaseModel):
    """Paginated list of memories."""

    memories: list[MemoryListItem]
    total: int
    limit: int
    offset: int
    has_more: bool


class RecallMemory(BaseModel):
    """Single memory item in recall results.

    Since v4.5.0 every item carries freshness signals:

    - ``staleness_score``: 0-100 (0 = fresh, 100 = fully stale).
    - ``staleness_status``: e.g. ``"fresh" | "aging" | "stale"``.
    - ``last_confirmed``: ISO timestamp the content was last confirmed.
    """

    id: str
    content: str
    score: float
    type: str
    importance: int
    tags: list[str] = Field(default_factory=list)
    staleness_score: int = 0
    staleness_status: str | None = None
    last_confirmed: str | None = None
    created_at: str


class RecallMeta(BaseModel):
    """Metadata about the recall query execution.

    ``token_budget`` and ``tokens_used`` are present only when the recall
    request set ``max_tokens`` (token-budget recall, v4.5.0+).
    """

    total_candidates: int
    returned: int
    scoring: str
    query_cached: bool
    response_cached: bool
    token_budget: int | None = None
    tokens_used: int | None = None


class RecallResult(BaseModel):
    """Recall search results with data and metadata."""

    data: list[RecallMemory]
    meta: RecallMeta
    estimated_tokens: int | None = None
    """Char-based token estimate (ceil(chars / 4)) for the query plus returned
    memory content. Always present on every recall response. `None` is reserved
    for the case where the server's token estimator is unavailable. Clients
    must handle both int and None. See docs/specs/api.md POST /memories/recall.
    """


class Project(BaseModel):
    """Project object."""

    id: str
    name: str
    description: str | None = None
    memory_count: int = 0
    created_at: str
    updated_at: str


class ProjectList(BaseModel):
    """Paginated list of projects."""

    projects: list[Project]
    total: int
    limit: int
    offset: int
    has_more: bool


class BatchItemResult(BaseModel):
    """Result for a single item in a batch operation."""

    index: int
    status: str  # "created" | "duplicate" | "error"
    memory: Memory | None = None
    error: dict[str, str] | None = None


class BatchResult(BaseModel):
    """Result of a batch memory creation."""

    total: int
    created: int
    duplicates: int
    errors: int
    results: list[BatchItemResult]


class BulkDeleteResult(BaseModel):
    """Result of a bulk tenant delete operation."""

    deleted: int


class ErasureRequest(BaseModel):
    """Erasure request."""

    request_id: str
    memory_id: str
    status: str
    requested_at: str
    scheduled_deletion_date: str
    message: str | None = None
    completed_at: str | None = None
    details: dict[str, Any] | None = None


class ExportAccount(BaseModel):
    """Account info in data export."""

    id: str
    email: str
    tier: str
    created_at: str


class ExportData(BaseModel):
    """Full data export."""

    account: ExportAccount
    projects: list[dict[str, Any]]
    memories: list[dict[str, Any]]
    exported_at: str
    format_version: str


class UsageMetric(BaseModel):
    """Single usage metric with used/limit/percentage."""

    used: int
    limit: int | None = None
    percentage: float | None = None


class Usage(BaseModel):
    """Account usage information."""

    tier: str
    period_start: str
    period_end: str
    memories_stored: UsageMetric
    recall_calls: UsageMetric
    projects: UsageMetric


class ApiError(BaseModel):
    """API error response body."""

    code: str
    message: str
    docs: str | None = None


class PromotionResult(BaseModel):
    """Partial memory shape returned by POST /memories/{id}/promote.

    The server returns a promotion-focused projection rather than a full
    Memory. Keeping a dedicated DTO avoids pretending absent fields (content,
    timestamps, embedding_status) are present.
    """

    id: str
    trust_state: str
    tenant_id: str
    verified_by: str | None = None
    verification_method: str | None = None
    metadata: dict[str, Any] | None = None
    project_id: str
    type: str
    importance: int = 5


class FeedbackResult(BaseModel):
    """Result of POST /memories/feedback (v4.5.0)."""

    updated: int


class Entity(BaseModel):
    """Single entity in the namespace entity graph (v4.5.0).

    PII entities appear under their stable IDs, never raw values.
    """

    name: str
    type: str
    is_pii: bool = False
    memory_count: int = 0


class EntityList(BaseModel):
    """Result of GET /entities (v4.5.0)."""

    entities: list[Entity]


class EntityMemoryItem(BaseModel):
    """Memory metadata returned by GET /entities/{name}/memories (v4.5.0).

    Metadata only (no content) -- fetch full content via
    ``client.memories.get(id)``.
    """

    id: str
    type: str
    importance: int = 5
    tags: list[str] = Field(default_factory=list)
    tenant_id: str
    project_id: str
    trust_state: str = "proposed"
    created_at: str
    updated_at: str


class EntityMemories(BaseModel):
    """Result of GET /entities/{name}/memories (v4.5.0)."""

    entity: str
    memories: list[EntityMemoryItem]
    total: int


class MemoryHealth(BaseModel):
    """Health object returned by GET /memories/{id}/health and
    POST /memories/{id}/refresh."""

    memory_id: str
    staleness_score: int = 0
    health_status: str
    last_accessed_at: str | None = None
    age_days: int = 0
    recommended_action: str | None = None
    decay_rate: float | None = None
    type: str | None = None
