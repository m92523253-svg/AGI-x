"""Provider-independent interface between AGI-XAT and the evaluated agent."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .models import AgentRequest, AgentResponse, Budget


@dataclass
class ExecutionContext:
    budget: Budget
    tool_calls_used: int = 0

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
