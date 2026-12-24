"""Persistent, deterministic mathematical mechanism learning for PROMETHEUS."""

from .mechanisms import (
    RationalExpression,
    RationalInputBound,
    RationalMechanism,
    RationalMechanismCompiler,
    MechanismExecutionError,
    mechanism_sha256,
)
from .compat import import_legacy_integer_program
from .smt import EquivalenceResult, verify_equivalent
from .synthesis import AffineSynthesisResult, SynthesisError, synthesize_affine_mechanism
from .registry import (
    GenomeStatus,
    RationalGenomeRegistry,
    ValidationReport,
)

__all__ = [
    "RationalExpression", "RationalInputBound", "RationalMechanism", "EquivalenceResult", "verify_equivalent",
    "RationalMechanismCompiler", "MechanismExecutionError",
    "mechanism_sha256", "GenomeStatus", "RationalGenomeRegistry",
    "ValidationReport", "import_legacy_integer_program", "AffineSynthesisResult", "SynthesisError", "synthesize_affine_mechanism",
]
