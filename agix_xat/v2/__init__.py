"""AGI-XAT 2.x provider-independent architecture contracts and adapters."""
from .contracts import (
    EvaluationInput, EvaluationResult, Evaluator, EvidenceEvent, EvidenceSink,
    MemoryKind, MemoryQuery, MemoryRecord, MemoryStore, ModelMessage,
    ModelProvider, ModelRequest, ModelResponse, ModelUsage, Plan, PlanRequest,
    PlanStep, Planner, TokenBudget,
)
from .json_memory import JsonFileMemoryStore
from .memory import SQLiteMemoryStore
from .postgres_memory import PostgresMemoryStore
from .integrity import IntegrityMemoryStore
from .memory_lifecycle import MemoryManager, RelationType, VerificationStatus
from .providers import OllamaProvider, OpenAICompatibleProvider, ProviderRequestError
from .routing import ModelRouter, ProviderNotFoundError, ProviderRegistry, RoutingBudget, RoutingExhaustedError
from .runtime_bridge import RouterFoundationModel, RuntimeMemoryFacade

__all__ = [
    "EvaluationInput", "EvaluationResult", "Evaluator", "EvidenceEvent",
    "IntegrityMemoryStore",
    "EvidenceSink", "JsonFileMemoryStore", "MemoryKind", "MemoryQuery",
    "MemoryRecord", "MemoryStore", "ModelMessage", "ModelProvider", "ModelRequest",
    "ModelResponse", "ModelUsage", "ModelRouter", "OllamaProvider",
    "OpenAICompatibleProvider", "PostgresMemoryStore", "Plan", "PlanRequest", "PlanStep", "Planner",
    "ProviderNotFoundError", "ProviderRegistry", "ProviderRequestError",
    "RoutingBudget", "RoutingExhaustedError", "RouterFoundationModel",
    "RuntimeMemoryFacade", "SQLiteMemoryStore", "TokenBudget",
    "MemoryManager", "RelationType", "VerificationStatus",
]
