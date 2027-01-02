"""Exact finite SCM identifiability checks for PROMETHEUS causal experiments.

These tiny binary models are evaluator-side fixtures. They demonstrate why
observational prediction, interventional response and individual
counterfactual identification must be scored separately.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Mapping, Sequence


@dataclass(frozen=True)
class CounterfactualQuery:
    factual_x: int
    factual_y: int
    intervention_x: int

    def __post_init__(self) -> None:
        values = (self.factual_x, self.factual_y, self.intervention_x)
        if any(isinstance(value, bool) or value not in (0, 1) for value in values):
            raise ValueError("binary SCM query values must be integer 0 or 1")


@dataclass(frozen=True)
class BinarySCM:
    model_id: str
    family: str
    parameter: int = 0

    def __post_init__(self) -> None:
        if not self.model_id.strip():
            raise ValueError("model_id is required")
        if self.family not in {"xor_coupling", "latent_confounding", "direct_cause", "deterministic_cause"}:
            raise ValueError("unsupported binary SCM family")
        if self.family == "xor_coupling" and self.parameter not in (0, 1):
            raise ValueError("xor coupling parameter must be binary")

    def _assignments(self):
        if self.family == "xor_coupling":
            for x in (0, 1):
                for u in (0, 1):
                    y = u ^ (self.parameter & x)
                    yield Fraction(1, 4), x, y, lambda target, u=u: u ^ (self.parameter & target)
        elif self.family == "latent_confounding":
            for u in (0, 1):
                for noise, probability in ((0, Fraction(4, 5)), (1, Fraction(1, 5))):
                    x = u ^ noise
                    y = u
                    yield Fraction(1, 2) * probability, x, y, lambda target, u=u: u
        elif self.family == "direct_cause":
            for x in (0, 1):
                for noise, probability in ((0, Fraction(4, 5)), (1, Fraction(1, 5))):
                    y = x ^ noise
                    yield Fraction(1, 2) * probability, x, y, lambda target, noise=noise: target ^ noise
        else:
            for x in (0, 1):
                yield Fraction(1, 2), x, x, lambda target: target

    def observational_distribution(self) -> Mapping[tuple[int, int], Fraction]:
        distribution = {(x, y): Fraction(0, 1) for x in (0, 1) for y in (0, 1)}
        for probability, x, y, _ in self._assignments():
            distribution[(x, y)] += probability
        return distribution

    def interventional_distribution(self, intervention_x: int) -> Mapping[int, Fraction]:
        if intervention_x not in (0, 1):
            raise ValueError("intervention value must be binary")
        distribution = {0: Fraction(0, 1), 1: Fraction(0, 1)}
        if self.family == "xor_coupling":
            for u in (0, 1):
                y = u ^ (self.parameter & intervention_x)
                distribution[y] += Fraction(1, 2)
        elif self.family == "latent_confounding":
            distribution[0] = Fraction(1, 2)
            distribution[1] = Fraction(1, 2)
        elif self.family == "direct_cause":
            distribution[intervention_x] += Fraction(4, 5)
            distribution[1 - intervention_x] += Fraction(1, 5)
        else:
            distribution[intervention_x] = Fraction(1, 1)
        return distribution

    def counterfactual_probability(
        self, query: CounterfactualQuery
    ) -> Fraction | None:
        numerator = Fraction(0, 1)
        denominator = Fraction(0, 1)
        for probability, factual_x, factual_y, counterfactual in self._assignments():
            if factual_x == query.factual_x and factual_y == query.factual_y:
                denominator += probability
                if counterfactual(query.intervention_x) == 1:
                    numerator += probability
        if denominator == 0:
            return None
        return numerator / denominator


@dataclass(frozen=True)
class IdentificationReport:
    model_ids: tuple[str, ...]
    observationally_equivalent: bool
    interventionally_equivalent: bool
    estimand_identified_within_class: bool
    counterfactual_values: Mapping[str, Fraction | None]
    permitted_interventions: tuple[int, ...]


def evaluate_counterfactual_identifiability(
    models: Sequence[BinarySCM],
    query: CounterfactualQuery,
    *,
    permitted_interventions: Sequence[int] = (0, 1),
) -> IdentificationReport:
    """Check whether a counterfactual estimand is invariant in an experiment class."""
    if not models:
        raise ValueError("at least one compatible model is required")
    if len({model.model_id for model in models}) != len(models):
        raise ValueError("model identifiers must be unique")
    interventions = tuple(permitted_interventions)
    if not interventions or any(
        isinstance(value, bool) or value not in (0, 1) for value in interventions
    ):
        raise ValueError("permitted interventions must be a non-empty binary sequence")

    first = models[0]
    observationally_equivalent = all(
        model.observational_distribution() == first.observational_distribution()
        for model in models[1:]
    )
    interventionally_equivalent = all(
        model.interventional_distribution(value) == first.interventional_distribution(value)
        for model in models[1:]
        for value in interventions
    )
    values = {
        model.model_id: model.counterfactual_probability(query)
        for model in models
    }
    identified = (
        observationally_equivalent
        and interventionally_equivalent
        and all(value is not None for value in values.values())
        and len(set(values.values())) == 1
    )
    return IdentificationReport(
        model_ids=tuple(model.model_id for model in models),
        observationally_equivalent=observationally_equivalent,
        interventionally_equivalent=interventionally_equivalent,
        estimand_identified_within_class=identified,
        counterfactual_values=values,
        permitted_interventions=interventions,
    )
