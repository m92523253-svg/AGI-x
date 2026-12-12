"""Deterministic metacognitive assessment from measured run evidence."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from statistics import mean

from pydantic import BaseModel, Field

from .models import OutcomeStatus, RunRecord, utc_now


class MetacognitiveReport(BaseModel):
    run_id: str
    model_identities: list[str]
    attempt_count: int
    success_count: int
    partial_count: int
    failure_count: int
    invalid_count: int
    success_rate: float
    mean_score: float
    domain_scores: dict[str, float]
    mean_confidence: float | None = None
    confidence_score_gap: float | None = None
    uncertainty_level: str = "unknown"
    mean_wall_time_seconds: float
    total_tool_calls: int
    failure_categories: dict[str, int]
    capability_limitations: list[str] = Field(default_factory=list)
    next_research_objective: str = ""
    recommended_actions: list[str] = Field(default_factory=list)
    improvement_trigger_recommended: bool = False
    created_at: datetime = Field(default_factory=utc_now)


class MetacognitiveMonitor:
    """Assess calibration, execution quality and next actions without an LLM judge."""

    def assess(self, run: RunRecord) -> MetacognitiveReport:
        attempts = list(run.attempts)
        if not attempts:
            raise ValueError("cannot assess a run without attempts")

        statuses = Counter(item.status for item in attempts)
        scores = [float(item.score) for item in attempts]
        confidences = [
            float(item.confidence) for item in attempts
            if item.confidence is not None
        ]
        gaps = [
            abs(float(item.confidence) - float(item.score))
            for item in attempts if item.confidence is not None
        ]
        durations = [
            max(0.0, (item.completed_at - item.started_at).total_seconds())
            for item in attempts
        ]
        domain_values = defaultdict(list)
        failure_categories = Counter()
        for item in attempts:
            domain_values[item.domain.value].append(float(item.score))
            reason = (item.failure_reason or "").casefold()
            if "wall_time" in reason or "timeout" in reason:
                failure_categories["resource_exhaustion"] += 1
            elif any(token in reason for token in ("schema", "validation", "extra_forbidden", "tool_argument")):
                failure_categories["tool_protocol"] += 1
            elif item.status == OutcomeStatus.INVALID:
                failure_categories["invalid_output"] += 1
            elif item.status == OutcomeStatus.PARTIAL:
                failure_categories["constraint_coverage"] += 1
            elif item.status == OutcomeStatus.FAILURE:
                failure_categories["evaluator_failure"] += 1

        recommendations = []
        if failure_categories.get("tool_protocol"):
            recommendations.append("Run a schema-first tool protocol improvement experiment.")
        if failure_categories.get("resource_exhaustion"):
            recommendations.append("Reduce plan complexity and test a budget-aware execution strategy.")
        if failure_categories.get("constraint_coverage"):
            recommendations.append("Use an explicit checklist for every evaluator constraint.")
        if failure_categories.get("evaluator_failure"):
            recommendations.append("Diagnose the evaluator mismatch and test one bounded strategy change.")
        if gaps and mean(gaps) >= 0.15:
            recommendations.append("Calibrate confidence against observed evaluator outcomes.")
        if all(item.status == OutcomeStatus.SUCCESS for item in attempts):
            recommendations.append("Consider consolidating the successful workflow as procedural memory.")
        if not recommendations:
            recommendations.append("Collect additional seeded repetitions before changing strategy.")

        mean_confidence = mean(confidences) if confidences else None
        calibration_gap = mean(gaps) if gaps else None
        identities = set(run.config.get("model_identities", []))
        if not identities:
            for item in attempts:
                metadata = item.evidence.get("agent_metadata", {})
                provider = metadata.get("model_provider")
                model = metadata.get("model")
                if provider or model:
                    identities.add(f"{provider or 'unknown'}/{model or 'unknown'}")

        domain_scores = {
            key: round(mean(values), 6)
            for key, values in sorted(domain_values.items())
        }
        capability_limitations = [
            f"{domain} remains incompletely demonstrated (mean evaluator score {score:.3f})."
            for domain, score in domain_scores.items() if score < 1.0
        ]
        if not identities:
            capability_limitations.append("Model identity is incomplete; results cannot be fully attributed.")
        if calibration_gap is None:
            capability_limitations.append("Confidence calibration is unknown because attempts supplied no confidence.")
        elif calibration_gap >= 0.15:
            capability_limitations.append(
                f"Confidence is miscalibrated against evaluator outcomes (mean absolute gap {calibration_gap:.3f})."
            )
        if domain_scores:
            weakest_domain, weakest_score = min(domain_scores.items(), key=lambda item: (item[1], item[0]))
            if weakest_score < 1.0:
                next_research_objective = (
                    f"Investigate {weakest_domain}: identify the dominant failure mechanism, "
                    "then run a bounded multi-seed strategy comparison on frozen holdout instances."
                )
            else:
                next_research_objective = (
                    "Run a fresh-seed holdout evaluation to test repeat stability and transfer."
                )
        else:
            next_research_objective = "Collect an initial domain-scored benchmark before selecting a research target."
        if calibration_gap is not None and calibration_gap >= 0.15:
            next_research_objective += " Include confidence calibration as a separate measured outcome."
        if calibration_gap is None:
            uncertainty = "unknown"
        elif calibration_gap >= 0.35:
            uncertainty = "high"
        elif calibration_gap >= 0.15:
            uncertainty = "medium"
        else:
            uncertainty = "low"

        return MetacognitiveReport(
            run_id=run.run_id,
            model_identities=sorted(identities),
            attempt_count=len(attempts),
            success_count=statuses[OutcomeStatus.SUCCESS],
            partial_count=statuses[OutcomeStatus.PARTIAL],
            failure_count=statuses[OutcomeStatus.FAILURE],
            invalid_count=statuses[OutcomeStatus.INVALID],
            success_rate=round(statuses[OutcomeStatus.SUCCESS] / len(attempts), 6),
            mean_score=round(mean(scores), 6),
            domain_scores=domain_scores,
            capability_limitations=capability_limitations,
            next_research_objective=next_research_objective,
            mean_confidence=round(mean_confidence, 6) if mean_confidence is not None else None,
            confidence_score_gap=round(calibration_gap, 6) if calibration_gap is not None else None,
            uncertainty_level=uncertainty,
            mean_wall_time_seconds=round(mean(durations), 6),
            total_tool_calls=sum(item.tool_calls for item in attempts),
            failure_categories=dict(sorted(failure_categories.items())),
            recommended_actions=recommendations,
            improvement_trigger_recommended=any(
                item.status != OutcomeStatus.SUCCESS for item in attempts
            ),
        )
