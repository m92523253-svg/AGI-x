"""PROMETHEUS extension contracts.

These are interfaces only. No implementation is registered by this package.
"""
from dataclasses import dataclass
from enum import Enum
from typing import Protocol, Any

class GenomeState(str, Enum):
    DISCOVERED="DISCOVERED"
    COMPILED="COMPILED"
    TESTED="TESTED"
    VERIFIED="VERIFIED"
    STORED="STORED"
    REUSED="REUSED"

@dataclass(frozen=True)
class CausalSkillGenome:
    genome_id: str
    mechanism: dict[str, Any]
    assumptions: list[str]
    invariants: list[str]
    counterexamples: list[str]
    applicability_boundaries: list[str]
    verification_history: list[dict[str, Any]]
    transfer_evidence: list[dict[str, Any]]
    state: GenomeState

class MechanismCompiler(Protocol):
    def compile(self, hypothesis: dict[str, Any]) -> CausalSkillGenome: ...

class CounterexampleGenerator(Protocol):
    def generate(self, genome: CausalSkillGenome, context: dict[str, Any]) -> list[dict[str, Any]]: ...

class Falsifier(Protocol):
    def falsify(self, genome: CausalSkillGenome, counterexamples: list[dict[str, Any]]) -> dict[str, Any]: ...

class MechanismVerifier(Protocol):
    def verify(self, genome: CausalSkillGenome, obligations: list[dict[str, Any]]) -> dict[str, Any]: ...

class MechanismStore(Protocol):
    def put(self, genome: CausalSkillGenome) -> str: ...
    def get(self, genome_id: str) -> CausalSkillGenome | None: ...

class CrossModelTransferEvaluator(Protocol):
    def evaluate(self, genome: CausalSkillGenome, source_model: str, target_model: str, controls: dict[str, Any]) -> dict[str, Any]: ...

class MechanismRecombiner(Protocol):
    def recombine(self, parents: list[CausalSkillGenome], constraints: dict[str, Any]) -> CausalSkillGenome: ...

class ControlledEvaluator(Protocol):
    def compare(self, treatment: dict[str, Any], controls: list[dict[str, Any]], protocol: dict[str, Any]) -> dict[str, Any]: ...
