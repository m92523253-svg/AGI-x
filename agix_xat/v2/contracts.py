"""Stable, provider-neutral contracts for the AGI-XAT 2.x architecture.

These interfaces define boundaries only. They do not select providers, grant
permissions, implement persistence, or alter the frozen 0.2.1 benchmark path.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Mapping, Protocol, Sequence, runtime_checkable


JsonMap = Mapping[str, Any]


@dataclass(frozen=True)
class TokenBudget:
    max_input_tokens: int
    max_output_tokens: int
    deadline: datetime | None = None

    def __post_init__(self) -> None:
        if self.max_input_tokens < 1 or self.max_output_tokens < 1:
            raise ValueError("token limits must be positive")
        if self.deadline is not None and (self.deadline.tzinfo is None or self.deadline.utcoffset() is None):
            raise ValueError("deadline must be timezone-aware")


@dataclass(frozen=True)
class ModelMessage:
    role: str
    content: str


@dataclass(frozen=True)
class ModelRequest:
    messages: Sequence[ModelMessage]
    budget: TokenBudget
    response_schema: JsonMap | None = None
    metadata: JsonMap = field(default_factory=dict)


@dataclass(frozen=True)
class ModelUsage:
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None


@dataclass(frozen=True)
class ModelResponse:
    text: str
    provider_id: str
    model_id: str
    finish_reason: str | None = None
    usage: ModelUsage = field(default_factory=ModelUsage)
    request_id: str | None = None
    metadata: JsonMap = field(default_factory=dict)


@runtime_checkable
class ModelProvider(Protocol):
    """A replaceable inference endpoint; provider SDK types never cross this boundary."""

    provider_id: str

    async def complete(self, request: ModelRequest) -> ModelResponse: ...

    async def health(self) -> bool: ...


class MemoryKind(str, Enum):
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"
    STRATEGY = "strategy"
    WORKING = "working"


@dataclass(frozen=True)
class MemoryRecord:
    record_id: str
    namespace: str
    kind: MemoryKind
    content: str
    provenance: JsonMap
    created_at: datetime
    confidence: float | None = None
    expires_at: datetime | None = None
    metadata: JsonMap = field(default_factory=dict)


@dataclass(frozen=True)
class MemoryQuery:
    namespace: str
    text: str
    kinds: Sequence[MemoryKind] = ()
    limit: int = 10
    min_confidence: float | None = None


@runtime_checkable
class MemoryStore(Protocol):
    """Durable memory abstraction. Implementations must enforce namespace policy."""

    async def put(self, record: MemoryRecord) -> str: ...

    async def get(self, namespace: str, record_id: str) -> MemoryRecord | None: ...

    async def search(self, query: MemoryQuery) -> Sequence[MemoryRecord]: ...


@dataclass(frozen=True)
class PlanStep:
    step_id: str
    objective: str
    depends_on: Sequence[str] = ()
    tool_requirements: Sequence[str] = ()
    risk: str = "LOW"


@dataclass(frozen=True)
class PlanRequest:
    objective: str
    context: JsonMap
    constraints: JsonMap
    budget: TokenBudget


@dataclass(frozen=True)
class Plan:
    plan_id: str
    steps: Sequence[PlanStep]
    rationale: str
    created_at: datetime
    planner_id: str


@runtime_checkable
class Planner(Protocol):
    async def create_plan(self, request: PlanRequest) -> Plan: ...


@dataclass(frozen=True)
class EvaluationInput:
    task_id: str
    task_version: str
    expected: JsonMap
    observed: JsonMap
    evidence_refs: Sequence[str] = ()


@dataclass(frozen=True)
class EvaluationResult:
    evaluator_id: str
    evaluator_version: str
    passed: bool
    score: float
    findings: Sequence[str] = ()
    evidence_refs: Sequence[str] = ()


@runtime_checkable
class Evaluator(Protocol):
    """Independent evaluator; it must not share mutable agent-owned answer state."""

    async def evaluate(self, item: EvaluationInput) -> EvaluationResult: ...


@dataclass(frozen=True)
class EvidenceEvent:
    event_type: str
    occurred_at: datetime
    objective_id: str
    actor: str
    payload: JsonMap
    correlation_id: str | None = None


@runtime_checkable
class EvidenceSink(Protocol):
    async def append(self, event: EvidenceEvent) -> str: ...
