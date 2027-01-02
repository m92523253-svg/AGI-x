"""Provider-independent interface between AGI-XAT and the evaluated agent."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Protocol

from .models import AgentRequest, AgentResponse, Budget


@dataclass
class ExecutionContext:
    budget: Budget
    tool_calls_used: int = 0
    model_calls_used: int = 0
    tokens_used: int = 0
    memory_reads_used: int = 0
    token_usage_methods: set[str] = field(default_factory=set)
    started_at: float = field(default_factory=time.monotonic)

    def remaining_wall_time(self) -> float:
        return max(0.0, self.budget.wall_time_seconds - (time.monotonic() - self.started_at))

    def record_tool_call(self) -> None:
        if self.tool_calls_used >= self.budget.max_tool_calls:
            raise RuntimeError("tool_call_budget_exceeded")
        self.tool_calls_used += 1


class AgentAdapter(Protocol):
    adapter_id: str

    async def execute(
        self, request: AgentRequest, context: ExecutionContext
    ) -> AgentResponse:
        """Execute one task using only the capabilities granted by context."""
        ...
