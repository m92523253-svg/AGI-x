"""Deterministic-first task routing with a hard model-off boundary."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Callable, Mapping


class EvidenceLevel(StrEnum):
    COMPUTED = "COMPUTED"
    NUMERICALLY_CHECKED = "NUMERICALLY_CHECKED"
    SYMBOLICALLY_CHECKED = "SYMBOLICALLY_CHECKED"
    PROPERTY_TESTED = "PROPERTY_TESTED"
    FORMALLY_VERIFIED = "FORMALLY_VERIFIED"
    UNVERIFIED = "UNVERIFIED"


class RouteStatus(StrEnum):
    COMPLETED = "COMPLETED"
    UNSUPPORTED = "UNSUPPORTED"
    PROVIDER_ERROR = "PROVIDER_ERROR"


@dataclass(frozen=True)
class Computation:
    value: Any
    evidence: EvidenceLevel = EvidenceLevel.COMPUTED
    verification_detail: str | None = None


@dataclass(frozen=True)
class RouteResult:
    status: RouteStatus
    engine: str
    reason: str
    elapsed_seconds: float
    value: Any = None
    evidence: EvidenceLevel = EvidenceLevel.UNVERIFIED
    provider_used: bool = False


Handler = Callable[[Mapping[str, Any]], Computation]


class DeterministicRouter:
    def __init__(self) -> None:
        self._handlers: dict[str, Handler] = {}

    def register(self, task_type: str, handler: Handler) -> None:
        if not task_type or task_type in self._handlers:
            raise ValueError("task type must be non-empty and uniquely registered")
        self._handlers[task_type] = handler

    def route(
        self,
        task_type: str,
        payload: Mapping[str, Any],
        *,
        model_mode: str | None = None,
        model_provider: Callable[[str, Mapping[str, Any]], Any] | None = None,
    ) -> RouteResult:
        mode = (model_mode or os.getenv("PROMETHEUS_MODEL_MODE", "optional")).strip().lower()
        if mode not in {"disabled", "optional", "required"}:
            raise ValueError("PROMETHEUS_MODEL_MODE must be disabled, optional, or required")
        started = time.perf_counter()
        handler = self._handlers.get(task_type)
        if handler is not None:
            try:
                result = handler(payload)
                if not isinstance(result, Computation):
                    raise TypeError("deterministic handlers must return Computation")
            except Exception:
                # Deterministic failures are not silently reinterpreted by a model.
                raise
            return RouteResult(
                RouteStatus.COMPLETED, "deterministic", "registered deterministic capability",
                time.perf_counter() - started, result.value, result.evidence, False,
            )
        if mode == "disabled":
            return RouteResult(
                RouteStatus.UNSUPPORTED, "none", "task is unsupported and model mode is disabled",
                time.perf_counter() - started,
            )
        if model_provider is None:
            return RouteResult(
                RouteStatus.UNSUPPORTED, "none", "no deterministic capability or configured model provider",
                time.perf_counter() - started,
            )
        try:
            value = model_provider(task_type, payload)
            return RouteResult(
                RouteStatus.COMPLETED, "model", "deterministic capability unavailable; provider fallback",
                time.perf_counter() - started, value, EvidenceLevel.UNVERIFIED, True,
            )
        except Exception as exc:
            return RouteResult(
                RouteStatus.PROVIDER_ERROR, "model", f"provider failed: {type(exc).__name__}",
                time.perf_counter() - started, evidence=EvidenceLevel.UNVERIFIED, provider_used=True,
            )
