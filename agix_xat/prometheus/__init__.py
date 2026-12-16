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
from .falsifier import FalsificationReport, MechanismFalsifier
from .genomes import (
    CausalSkillGenome,
    GenomeStatus,
    SQLiteGenomeRegistry,
    TransferReceipt,
    VerificationReceipt,
    create_candidate_genome,
)
from .mechanisms import (
    ExecutionLimits,
    Expression,
    InputBound,
    MechanismCompiler,
    MechanismProgram,
    MechanismValidationError,
    program_sha256,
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
    "CausalSkillGenome",
    "EvaluationReport",
    "ExecutionLimits",
    "ExperimentProposal",
    "ExperimentRecord",
    "FalsificationReport",
    "Expression",
    "GenomeStatus",
    "InputBound",
    "MechanismCompiler",
    "MechanismFalsifier",
    "MechanismHypothesis",
    "MechanismProgram",
    "MechanismValidationError",
    "Observation",
    "PredictedOutcome",
    "SQLiteGenomeRegistry",
    "TransferReceipt",
    "VerificationReceipt",
    "WorldBundle",
    "WorldKind",
    "WorldSession",
    "build_world",
    "create_candidate_genome",
    "predict_hypothesis",
    "program_sha256",
]
