"""Prediction-first active experiment selection for PROMETHEUS.

The selector operates only on candidate hypotheses and candidate actions. It
never receives the hidden evaluator or environment answer key.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Sequence

from .worlds import (
    Action,
    MechanismHypothesis,
    Observation,
    WorldKind,
    predict_hypothesis,
)


@dataclass(frozen=True)
class PredictedOutcome:
    output: Mapping[str, int]
    probability: float
    supporting_hypotheses: tuple[int, ...]


@dataclass(frozen=True)
class ExperimentProposal:
    proposal_id: str
    action: Action
    step: int
    cost: float
    information_gain_bits: float
    outcomes: tuple[PredictedOutcome, ...]
    hypothesis_count: int


@dataclass(frozen=True)
class ExperimentRecord:
    proposal_id: str
    action: Action
    step: int
    predicted_outcomes: tuple[PredictedOutcome, ...]
    observed_output: Mapping[str, int]
    surviving_hypothesis_indices: tuple[int, ...]
    eliminated_hypothesis_indices: tuple[int, ...]
    misspecified: bool


class ActiveExperimentalist:
    """Select tests that separate current hypotheses and log predictions first."""

    def __init__(
        self,
        world_kind: WorldKind | str,
        hypotheses: Sequence[MechanismHypothesis],
        *,
        max_experiments: int = 32,
    ) -> None:
        if not hypotheses:
            raise ValueError("at least one candidate hypothesis is required")
        if max_experiments < 1 or max_experiments > 256:
            raise ValueError("max_experiments must be between 1 and 256")
        self.world_kind = WorldKind(world_kind)
        self._hypotheses = list(hypotheses)
        self.max_experiments = max_experiments
        self._proposals: dict[str, ExperimentProposal] = {}
        self.records: list[ExperimentRecord] = []
        self._next_id = 1

    @property
    def hypotheses(self) -> tuple[MechanismHypothesis, ...]:
        return tuple(self._hypotheses)

    @property
    def remaining_budget(self) -> int:
        return self.max_experiments - len(self.records)

    @staticmethod
    def _signature(output: Mapping[str, int]) -> tuple[tuple[str, int], ...]:
        return tuple(sorted((str(key), int(value)) for key, value in output.items()))

    @staticmethod
    def _entropy(counts: Sequence[int]) -> float:
        total = sum(counts)
        if total <= 0:
            return 0.0
        return -sum(
            (count / total) * math.log2(count / total)
            for count in counts if count
        )

    def propose(
        self,
        candidates: Sequence[tuple[Action, float]],
        *,
        step: int,
    ) -> ExperimentProposal | None:
        """Choose maximum predictive disagreement per unit cost.

        Each candidate is an (action, positive_cost) pair. A None result means
        no available experiment distinguishes the current hypothesis set.
        """
        if self.remaining_budget <= 0:
            raise RuntimeError("experimentalist budget exhausted")
        if self._proposals:
            raise RuntimeError("record the pending prediction before proposing another experiment")
        if not candidates:
            raise ValueError("at least one candidate action is required")
        if isinstance(step, bool) or not isinstance(step, int) or step < 0:
            raise ValueError("step must be a non-negative integer")

        ranked = []
        for action, cost in candidates:
            if not math.isfinite(cost) or cost <= 0:
                raise ValueError("experiment cost must be finite and positive")
            groups: dict[tuple[tuple[str, int], ...], list[int]] = {}
            outputs: dict[tuple[tuple[str, int], ...], Mapping[str, int]] = {}
            try:
                for index, hypothesis in enumerate(self._hypotheses):
                    output = predict_hypothesis(
                        self.world_kind, hypothesis, action, step
                    )
                    signature = self._signature(output)
                    groups.setdefault(signature, []).append(index)
                    outputs[signature] = dict(output)
            except (KeyError, TypeError, ValueError, ZeroDivisionError):
                continue
            counts = [len(indices) for indices in groups.values()]
            information_gain = self._entropy(counts)
            if information_gain <= 0:
                continue
            outcomes = tuple(
                PredictedOutcome(
                    output=outputs[signature],
                    probability=len(indices) / len(self._hypotheses),
                    supporting_hypotheses=tuple(indices),
                )
                for signature, indices in sorted(groups.items())
            )
            ranked.append((
                information_gain / cost,
                information_gain,
                action.operation,
                tuple(sorted(action.inputs.items())),
                action,
                cost,
                outcomes,
            ))

        if not ranked:
            return None
        ranked.sort(key=lambda item: (-item[0], -item[1], item[2], item[3]))
        _, information_gain, _, _, action, cost, outcomes = ranked[0]
        proposal_id = f"experiment-{self._next_id:04d}"
        self._next_id += 1
        proposal = ExperimentProposal(
            proposal_id=proposal_id,
            action=action,
            step=step,
            cost=cost,
            information_gain_bits=information_gain,
            outcomes=outcomes,
            hypothesis_count=len(self._hypotheses),
        )
        self._proposals[proposal_id] = proposal
        return proposal

    def replace_hypotheses(self, hypotheses: Sequence[MechanismHypothesis]) -> None:
        """Install a revised candidate set after a misspecification finding."""
        if self._proposals:
            raise RuntimeError("cannot revise hypotheses while a proposal is pending")
        if not hypotheses:
            raise ValueError("revised hypothesis set cannot be empty")
        self._hypotheses = list(hypotheses)

    def record_outcome(self, proposal_id: str, observation: Observation) -> ExperimentRecord:
        """Record a result only after a matching prediction has been created."""
        proposal = self._proposals.pop(proposal_id, None)
        if proposal is None:
            raise ValueError("unknown, already completed, or unrecorded proposal")
        if observation.operation != proposal.action.operation:
            self._proposals[proposal_id] = proposal
            raise ValueError("observation operation does not match proposal")
        if dict(observation.inputs) != dict(proposal.action.inputs):
            self._proposals[proposal_id] = proposal
            raise ValueError("observation inputs do not match proposal")
        if observation.step != proposal.step:
            self._proposals[proposal_id] = proposal
            raise ValueError("observation step does not match proposal")

        observed_signature = self._signature(observation.output)
        predicted_support = set()
        for outcome in proposal.outcomes:
            if self._signature(outcome.output) == observed_signature:
                predicted_support.update(outcome.supporting_hypotheses)

        # Map current indices to the proposal's indices. The current list is
        # unchanged between propose and record; concurrent proposals should
        # be serialized by the orchestrator.
        surviving = tuple(sorted(predicted_support))
        eliminated = tuple(
            index for index in range(proposal.hypothesis_count)
            if index not in predicted_support
        )
        misspecified = not surviving
        self._hypotheses = [
            hypothesis for index, hypothesis in enumerate(self._hypotheses)
            if index in predicted_support
        ]
        record = ExperimentRecord(
            proposal_id=proposal_id,
            action=proposal.action,
            step=proposal.step,
            predicted_outcomes=proposal.outcomes,
            observed_output=dict(observation.output),
            surviving_hypothesis_indices=surviving,
            eliminated_hypothesis_indices=eliminated,
            misspecified=misspecified,
        )
        self.records.append(record)
        return record
