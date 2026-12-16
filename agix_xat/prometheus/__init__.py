"""PROMETHEUS experimental modules for AGI-XAT 2.0.

This package is an isolated research track. It does not alter the frozen
AGI-XAT 0.2.1 benchmark registry or evaluator.
"""

from .composition import (
    CompositionCompiler,
    CompositionPlan,
    CompositionResult,
    CompositionStep,
    SourceRef,
    composition_sha256,
)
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
    "CompositionCompiler",
    "CompositionPlan",
    "CompositionResult",
    "CompositionStep",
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
    "SourceRef",
    "TransferReceipt",
    "VerificationReceipt",
    "WorldBundle",
    "WorldKind",
    "WorldSession",
    "build_world",
    "composition_sha256",
    "create_candidate_genome",
    "predict_hypothesis",
    "program_sha256",
]
