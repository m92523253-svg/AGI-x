"""AGI-XAT 2.x provider-independent architecture contracts and adapters."""

from .contracts import (
    EvaluationInput, EvaluationResult, Evaluator, EvidenceEvent, EvidenceSink,
    MemoryKind, MemoryQuery, MemoryRecord, MemoryStore, ModelMessage,
    ModelProvider, ModelRequest, ModelResponse, ModelUsage, Plan, PlanRequest,
    PlanStep, Planner, TokenBudget,
)
from .memory import SQLiteMemoryStore
from .providers import OllamaProvider, OpenAICompatibleProvider, ProviderRequestError

__all__ = [
    "EvaluationInput", "EvaluationResult", "Evaluator", "EvidenceEvent",
    "EvidenceSink", "MemoryKind", "MemoryQuery", "MemoryRecord", "MemoryStore",
    "ModelMessage", "ModelProvider", "ModelRequest", "ModelResponse",
    "ModelUsage", "OllamaProvider", "OpenAICompatibleProvider", "Plan",
    "PlanRequest", "PlanStep", "Planner", "ProviderRequestError",
    "SQLiteMemoryStore", "TokenBudget",
]
