"""Provider registry and bounded, budget-aware model routing."""
from __future__ import annotations
import asyncio, time
from datetime import datetime, timezone
from dataclasses import dataclass
from typing import Mapping, Sequence
from .contracts import ModelProvider, ModelRequest, ModelResponse

class ProviderNotFoundError(LookupError): pass
class RoutingExhaustedError(RuntimeError):
    def __init__(self, message: str, failures: Sequence[str]):
        super().__init__(message); self.failures = tuple(failures)

@dataclass(frozen=True)
class RoutingBudget:
    max_total_attempts: int = 3
    max_attempts_per_provider: int = 2
    max_elapsed_seconds: float = 30.0
    retry_backoff_seconds: float = 0.1
    def __post_init__(self):
        if self.max_total_attempts < 1 or self.max_attempts_per_provider < 1: raise ValueError("attempt limits must be positive")
        if self.max_elapsed_seconds <= 0 or self.retry_backoff_seconds < 0: raise ValueError("invalid time budget")

class ProviderRegistry:
    """Named provider registry; registration does not grant execution permissions."""
    def __init__(self): self._providers: dict[str, ModelProvider] = {}
    def register(self, name: str, provider: ModelProvider, *, replace: bool = False):
        key = name.strip()
        if not key: raise ValueError("provider name must be non-empty")
        if key in self._providers and not replace: raise ValueError(f"provider already registered: {key}")
        self._providers[key] = provider
    def get(self, name: str) -> ModelProvider:
        try: return self._providers[name]
        except KeyError as exc: raise ProviderNotFoundError(name) from exc
    def names(self) -> tuple[str, ...]: return tuple(sorted(self._providers))

class ModelRouter:
    """Ordered failover within explicit per-provider, total-attempt and elapsed budgets."""
    def __init__(self, registry: ProviderRegistry, routes: Mapping[str, Sequence[str]], *, budget: RoutingBudget | None = None):
        self.registry, self.routes = registry, {k: tuple(v) for k,v in routes.items()}
        self.budget = budget or RoutingBudget()
        for route, names in self.routes.items():
            if not route.strip() or not names: raise ValueError("routes need a name and providers")
            for name in names: registry.get(name)
    async def complete(self, route: str, request: ModelRequest) -> ModelResponse:
        names = self.routes.get(route)
        if names is None: raise ProviderNotFoundError(f"unknown route: {route}")
        deadline = time.monotonic() + self.budget.max_elapsed_seconds
        if request.budget.deadline is not None:
            remaining_wall = (request.budget.deadline - datetime.now(timezone.utc)).total_seconds()
            if remaining_wall <= 0:
                raise RoutingExhaustedError("request deadline already expired", ())
            deadline = min(deadline, time.monotonic() + remaining_wall)
        attempts, failures = 0, []
        for name in names:
            provider = self.registry.get(name)
            for local_attempt in range(self.budget.max_attempts_per_provider):
                if attempts >= self.budget.max_total_attempts or time.monotonic() >= deadline:
                    raise RoutingExhaustedError("routing resource budget exhausted", failures)
                attempts += 1
                try:
                    return await asyncio.wait_for(provider.complete(request), timeout=max(0.001, deadline-time.monotonic()))
                except asyncio.CancelledError: raise
                except Exception as exc:
                    failures.append(f"{name} attempt {local_attempt+1}: {type(exc).__name__}: {exc}")
                    if local_attempt+1 < self.budget.max_attempts_per_provider:
                        delay = min(self.budget.retry_backoff_seconds * (2**local_attempt), max(0, deadline-time.monotonic()))
                        if delay: await asyncio.sleep(delay)
        raise RoutingExhaustedError("all configured providers failed within routing budget", failures)
