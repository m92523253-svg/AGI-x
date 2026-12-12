"""Paired, evidence-gated tournament for competing AGI-XAT strategies.

Every candidate is tested against the same frozen task IDs, seeds, repetitions,
model identity and starting conditions. Only the independently replay-verified
winner may be promoted to procedural memory. Strategy patches cannot alter
evaluators, permissions, tools or resource budgets.
"""
from __future__ import annotations

from datetime import datetime
from typing import Sequence
from uuid import uuid4

from pydantic import BaseModel, Field

from .learning import (\n    ImprovementEngine, ImprovementResult, StrategyProposal, StrategyProposer, FailureDiagnosis,\n)
from .models import Budget, utc_now
from .strategy_verification import independently_verify_and_promote
from .adapter import AgentAdapter


async def generate_competing_strategies(
    diagnosis: FailureDiagnosis,
    proposers: Sequence[StrategyProposer],
) -> list[StrategyProposal]:
    """Generate 2..5 distinct strategy candidates from independent proposer calls."""
    proposers = list(proposers)
    if not 2 <= len(proposers) <= 5:
        raise ValueError("strategy generation requires 2..5 proposer instances")
    proposals = []
    for proposer in proposers:
        proposal = await proposer.propose(diagnosis)
        if proposal.task_ids != [diagnosis.task_id]:
            raise ValueError("generated strategy must target only the diagnosed frozen task")
        proposals.append(proposal)
    instructions = [item.instruction.strip().casefold() for item in proposals]
    if len(set(instructions)) != len(instructions):
        raise ValueError("strategy proposers generated duplicate instructions")
    if len({item.proposal_id for item in proposals}) != len(proposals):
        raise ValueError("strategy proposers generated duplicate proposal IDs")
    return proposals


class TournamentCandidateResult(BaseModel):
    proposal_id: str
    proposal_sha256: str
    experiment_id: str
    accepted_by_paired_gate: bool
    independently_verified: bool
    baseline_mean_score: float
    candidate_mean_score: float
    rejection_reasons: list[str] = Field(default_factory=list)
    verification: dict = Field(default_factory=dict)


class StrategyTournamentResult(BaseModel):
    tournament_id: str
    task_ids: list[str]
    seeds: list[int]
    repetitions: int
    candidates: list[TournamentCandidateResult]
    selected_proposal_id: str | None = None
    selected_experiment_id: str | None = None
    selected_score: float | None = None
    promotion: dict = Field(default_factory=dict)
    completed_at: datetime = Field(default_factory=utc_now)


async def run_strategy_tournament(
    engine: ImprovementEngine,
    adapter: AgentAdapter,
    proposals: Sequence[StrategyProposal],
    *,
    seeds: Sequence[int],
    repetitions: int = 2,
    budget: Budget | None = None,
    tournament_id: str | None = None,
) -> StrategyTournamentResult:
    """Evaluate 2..5 strategies on identical frozen instances and promote one winner.

    Candidate experiments are deliberately sequential to avoid resource contention
    and model-provider rate-limit effects. Each ImprovementEngine run creates
    paired baseline/candidate arms with the same task hash, evaluator and seed.
    """
    proposals = list(proposals)
    if not 2 <= len(proposals) <= 5:
        raise ValueError("a strategy tournament requires 2..5 competing proposals")
    if len({p.proposal_id for p in proposals}) != len(proposals):
        raise ValueError("proposal IDs must be unique")
    task_ids = list(proposals[0].task_ids)
    if not task_ids or any(list(p.task_ids) != task_ids for p in proposals):
        raise ValueError("all candidates must target the same ordered frozen task IDs")
    seed_list = list(dict.fromkeys(int(seed) for seed in seeds))
    if not seed_list:
        raise ValueError("at least one seed is required")
    if repetitions < 2:
        raise ValueError("at least two repetitions are required")

    tournament_id = tournament_id or str(uuid4())
    candidate_results: list[TournamentCandidateResult] = []
    eligible: list[tuple[ImprovementResult, dict]] = []

    for index, proposal in enumerate(proposals, start=1):
        experiment_id = f"{tournament_id}:candidate:{index}"
        result = await engine.run(
            adapter,
            proposal,
            seeds=seed_list,
            repetitions=repetitions,
            budget=budget,
            experiment_id=experiment_id,
        )
        verification = await independently_verify_and_promote(
            engine.store, None, result
        )
        independently_verified = bool(verification.get("passed"))
        reasons = list(result.rejection_reasons)
        if not independently_verified:
            reasons.append("independent_raw_replay_verification_failed")
        candidate_results.append(TournamentCandidateResult(
            proposal_id=proposal.proposal_id,
            proposal_sha256=proposal.sha256,
            experiment_id=experiment_id,
            accepted_by_paired_gate=result.accepted,
            independently_verified=independently_verified,
            baseline_mean_score=result.baseline_mean_score,
            candidate_mean_score=result.candidate_mean_score,
            rejection_reasons=reasons,
            verification=verification,
        ))
        if result.accepted and independently_verified:
            eligible.append((result, verification))

    selected = None
    promotion = {"procedure_promoted": False, "reason": "no_candidate_passed_all_gates"}
    if eligible:
        # Highest independently replayed score wins. Ties are deterministic:
        # larger gain, then lexicographically smaller proposal hash.
        eligible.sort(key=lambda item: (
            -float(item[1]["candidate_mean_replayed"]),
            -(float(item[1]["candidate_mean_replayed"]) - float(item[1]["baseline_mean_replayed"])),
            item[0].proposal_sha256,
        ))
        selected = eligible[0][0]
        promotion = await independently_verify_and_promote(
            engine.store, engine.memory_manager, selected
        )
        if not promotion.get("passed"):
            raise RuntimeError("selected strategy failed its final independent verification")
        if engine.memory_manager is None:
            promotion["procedure_promoted"] = False
            promotion["promotion_skipped_reason"] = "no_memory_manager_configured"

    return StrategyTournamentResult(
        tournament_id=tournament_id,
        task_ids=task_ids,
        seeds=seed_list,
        repetitions=repetitions,
        candidates=candidate_results,
        selected_proposal_id=selected.proposal_id if selected else None,
        selected_experiment_id=selected.experiment_id if selected else None,
        selected_score=selected.candidate_mean_score if selected else None,
        promotion=promotion,
    )
