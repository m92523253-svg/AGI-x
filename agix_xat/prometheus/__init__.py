"""PROMETHEUS experimental modules for AGI-XAT 2.0.

This package is an isolated research track. It does not alter the frozen
AGI-XAT 0.2.1 benchmark registry or evaluator.
"""

from .experimentalist import (
    ActiveExperimentalist,
    ExperimentProposal,
    ExperimentRecord,
    PredictedOutcome,
)
from .worlds import (
    Action,
    EvaluationReport,
    MechanismHypothesis,
    Observation,
    WorldBundle,
    WorldKind,
    WorldSession,
    build_world,
    predict_hypothesis,
)

__all__ = [
    "Action",
    "ActiveExperimentalist",
    "EvaluationReport",
    "ExperimentProposal",
    "ExperimentRecord",
    "MechanismHypothesis",
    "Observation",
    "PredictedOutcome",
    "WorldBundle",
    "WorldKind",
    "WorldSession",
    "build_world",
    "predict_hypothesis",
]
