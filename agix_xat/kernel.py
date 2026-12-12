"""Model-independent cognitive orchestration for AGI-XAT."""
from __future__ import annotations

from typing import Sequence

from pydantic import BaseModel, Field

from .adapter import AgentAdapter
from .learning import ImprovementEngine, ImprovementResult
from .metacognition import MetacognitiveMonitor, MetacognitiveReport
from .models import Budget, RunRecord
from .runner import XATRunner
from .storage import XATStore


class CognitiveRunResult(BaseModel):
    run: RunRecord
    metacognition: MetacognitiveReport
    improvement_results: list[ImprovementResult] = Field(default_factory=list)


class CognitiveKernel:
    """Compose independent memory, execution, verification, learning and metacognition services.

    The kernel does not own an LLM or provider SDK. A replaceable AgentAdapter is
    supplied for each run; durable memory, the frozen task evaluators, evidence
    store and metacognitive monitor remain stable across model changes.
    """

    def __init__(
        self, store: XATStore, *, memory_manager=None,
        improvement_engine: ImprovementEngine | None = None,
        monitor: MetacognitiveMonitor | None = None,
        max_auto_improvements: int = 1, max_concurrency: int = 2,
    ):
        self.store = store
        self.memory_manager = memory_manager
        self.improvement_engine = improvement_engine
        self.monitor = monitor or MetacognitiveMonitor()
        self.max_auto_improvements = max(0, min(int(max_auto_improvements), 3))
        self.max_concurrency = max(1, min(int(max_concurrency), 4))
        self.store.initialize()

    def assess_existing(self, run: RunRecord) -> MetacognitiveReport:
        """Rebuild a missing assessment after recovery without rerunning the model."""
        report = self.monitor.assess(run)
        self.store.save_metacognitive_report(run.run_id, report.model_dump_json())
        return report

    async def run(
        self, adapter: AgentAdapter, *, seeds: Sequence[int],
        selected_task_ids: Sequence[str] | None = None,
        budget: Budget | None = None, run_id: str | None = None,
        auto_improve: bool = False,
    ) -> CognitiveRunResult:
        if auto_improve and self.improvement_engine is None:
            raise ValueError("auto_improve requires a configured ImprovementEngine")
        run = await XATRunner(
            adapter, store=self.store, memory_manager=self.memory_manager,
            max_concurrency=self.max_concurrency,
        ).run(
            seeds=seeds,
            selected_task_ids=selected_task_ids,
            budget=budget,
            run_id=run_id,
        )
        report = self.assess_existing(run)

        improvements = []
        if auto_improve and self.max_auto_improvements:
            eligible = [
                attempt for attempt in run.attempts
                if attempt.score < 1.0
            ][:self.max_auto_improvements]
            for attempt in eligible:
                improvements.append(await self.improvement_engine.improve_from_failure(
                    adapter,
                    attempt,
                    seeds=[attempt.seed],
                    repetitions=2,
                    budget=budget,
                ))
        return CognitiveRunResult(
            run=run,
            metacognition=report,
            improvement_results=improvements,
        )
