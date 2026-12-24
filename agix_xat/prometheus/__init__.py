"""PROMETHEUS experimental modules for AGI-XAT 2.0.

This package is an isolated research track. It does not alter the frozen
AGI-XAT 0.2.1 benchmark registry or evaluator.
"""

from .adversarial import run_rule_drift_falsification
from .recombination_experiment import run_composition_campaign, run_composition_pair
from .composition import (
    CompositionCompiler,
    CompositionLimits,
    CompositionPlan,
    CompositionResult,
    CompositionStep,
    SourceRef,
    composition_sha256,
)
from .discovery import (
    AgentWorldView,
    DiscoveryOutcome,
    DiscoveryTrace,
    affine_hypothesis_prior,
    compile_affine_hypothesis,
    run_affine_discovery,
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
from .identifiability import (
    BinarySCM,
    CounterfactualQuery,
    IdentificationReport,
    evaluate_counterfactual_identifiability,
)
from .mechanisms import (
    ExecutionBudget,
    ExecutionLimits,
    Expression,
    InputBound,
    MechanismCompiler,
    MechanismProgram,
    MechanismValidationError,
    program_sha256,
)
from .transfer import (
    TransferAttempt,
    TransferCondition,
    TransferReport,
    run_transfer_comparison,
    verify_transfer_report,
)
from .swarm import (
    AgentRole,
    SQLiteSwarmLedger,
    SwarmOrchestrator,
    SwarmTask,
    TaskOutcome,
    TaskState,
    default_prometheus_tasks,
    seed_default_prometheus_tasks,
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
    "run_rule_drift_falsification",
    "run_composition_campaign",
    "run_composition_pair",
    "AgentWorldView",
    "DiscoveryOutcome",
    "DiscoveryTrace",
    "AgentRole",
    "ActiveExperimentalist",
    "BinarySCM",
    "CausalSkillGenome",
    "CounterfactualQuery",
    "CompositionCompiler",
    "CompositionLimits",
    "CompositionPlan",
    "CompositionResult",
    "CompositionStep",
    "EvaluationReport",
    "ExecutionBudget",
    "ExecutionLimits",
    "ExperimentProposal",
    "ExperimentRecord",
    "FalsificationReport",
    "Expression",
    "GenomeStatus",
    "IdentificationReport",
    "InputBound",
    "MechanismCompiler",
    "MechanismFalsifier",
    "MechanismHypothesis",
    "MechanismProgram",
    "MechanismValidationError",
    "Observation",
    "PredictedOutcome",
    "SQLiteGenomeRegistry",
    "SQLiteSwarmLedger",
    "SourceRef",
    "SwarmOrchestrator",
    "SwarmTask",
    "TaskOutcome",
    "TaskState",
    "TransferAttempt",
    "TransferCondition",
    "TransferReport",
    "TransferReceipt",
    "VerificationReceipt",
    "WorldBundle",
    "WorldKind",
    "WorldSession",
    "affine_hypothesis_prior",
    "compile_affine_hypothesis",
    "run_affine_discovery",
    "build_world",
    "composition_sha256",
    "default_prometheus_tasks",
    "create_candidate_genome",
    "evaluate_counterfactual_identifiability",
    "predict_hypothesis",
    "seed_default_prometheus_tasks",
    "run_transfer_comparison",
    "verify_transfer_report",
    "program_sha256",
]
