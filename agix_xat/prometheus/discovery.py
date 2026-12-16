"""End-to-end, seed-blind affine discovery for PROMETHEUS.

The discovery routine receives only an agent-facing capability view. It never
receives the evaluator, answer key, or environment seed. The orchestrator uses
the separate evaluator only after the hypothesis has been selected.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Sequence

from .experimentalist import ActiveExperimentalist, ExperimentRecord
from .falsifier import MechanismFalsifier
from .genomes import (
    GenomeStatus,
    SQLiteGenomeRegistry,
    VerificationReceipt,
    create_candidate_genome,
)
from .mechanisms import (
    Expression,
    InputBound,
    MechanismCompiler,
    MechanismProgram,
    program_sha256,
)
from .worlds import Action, MechanismHypothesis, WorldBundle, WorldKind, WorldSession


@dataclass(frozen=True)
class AgentWorldView:
    """Narrow agent capability; no seed, evaluator, or hidden-rule accessor."""

    kind: str
    description: str
    allowed_operations: tuple[str, ...]
    max_actions: int
    _perform_action: object
    _read_public_state: object

    @classmethod
    def from_session(cls, session: WorldSession) -> "AgentWorldView":
        state = session.public_state()
        return cls(
            kind=state["kind"],
            description=state["description"],
            allowed_operations=tuple(state["allowed_operations"]),
            max_actions=state["max_actions"],
            _perform_action=session.perform,
            _read_public_state=session.public_state,
        )

    @property
    def remaining_actions(self) -> int:
        state = self._read_public_state()
        return int(state["max_actions"]) - int(state["actions_used"])

    def public_state(self) -> dict:
        state = dict(self._read_public_state())
        # The current world_id is a truncated digest of the environment seed;
        # do not expose it to the discovery process as a seed side channel.
        state.pop("world_id", None)
        state.pop("seed", None)
        return state

    def perform(self, action: Action):
        if action.operation not in self.allowed_operations:
            raise ValueError("operation is not available through this agent view")
        return self._perform_action(action)


@dataclass(frozen=True)
class DiscoveryTrace:
    hypothesis_count_initial: int
    hypothesis_count_remaining: int
    selected_hypothesis: MechanismHypothesis | None
    records: tuple[ExperimentRecord, ...]
    status: str


@dataclass(frozen=True)
class DiscoveryOutcome:
    report: dict
    genome_status: GenomeStatus | None


def affine_hypothesis_prior() -> tuple[MechanismHypothesis, ...]:
    """Public, preregistered hypothesis prior; independent of environment seed."""
    return tuple(
        MechanismHypothesis("affine", {"multiplier": multiplier, "offset": offset})
        for multiplier in range(2, 8)
        for offset in range(-9, 13)
    )


def _discover_from_view(
    view: AgentWorldView,
    *,
    max_experiments: int = 8,
    candidate_inputs: Sequence[int] = (-11, -7, -3, 1, 5, 9, 13),
) -> DiscoveryTrace:
    if view.kind != WorldKind.ARITHMETIC.value:
        raise ValueError("the first autonomous discovery runner supports arithmetic worlds")
    hypotheses = affine_hypothesis_prior()
    initial_count = len(hypotheses)
    learner = ActiveExperimentalist(
        WorldKind.ARITHMETIC, hypotheses, max_experiments=max_experiments
    )
    for _ in range(max_experiments):
        state = view.public_state()
        candidates = [
            (Action("query", {"x": value}), 1.0)
            for value in candidate_inputs
        ]
        proposal = learner.propose(candidates, step=int(state["actions_used"]))
        if proposal is None:
            break
        observation = view.perform(proposal.action)
        record = learner.record_outcome(proposal.proposal_id, observation)
        if record.misspecified:
            return DiscoveryTrace(
                initial_count, 0, None, tuple(learner.records), "HYPOTHESIS_SPACE_MISSPECIFIED"
            )
        if len(learner.hypotheses) == 1:
            break

    selected = learner.hypotheses[0] if len(learner.hypotheses) == 1 else None
    return DiscoveryTrace(
        hypothesis_count_initial=initial_count,
        hypothesis_count_remaining=len(learner.hypotheses),
        selected_hypothesis=selected,
        records=tuple(learner.records),
        status="DISCOVERED" if selected else "INSUFFICIENT_EVIDENCE",
    )


def compile_affine_hypothesis(hypothesis: MechanismHypothesis) -> MechanismProgram:
    if hypothesis.family != "affine":
        raise ValueError("only affine hypotheses can be compiled by this compiler")
    if set(hypothesis.parameters) != {"multiplier", "offset"}:
        raise ValueError("affine hypothesis has an invalid parameter contract")
    multiplier = hypothesis.parameters["multiplier"]
    offset = hypothesis.parameters["offset"]
    if any(isinstance(v, bool) or not isinstance(v, int) for v in (multiplier, offset)):
        raise TypeError("affine parameters must be integers")
    expression = Expression.binary(
        "add",
        Expression.binary("mul", Expression.constant(multiplier), Expression.input("x")),
        Expression.constant(offset),
    )
    return MechanismProgram(
        program_id="discovered_affine",
        inputs=("x",),
        outputs={"y": expression},
        preconditions=(InputBound("x", -1_000_000, 1_000_000),),
        input_types={"x": "integer"},
        output_types={"y": "integer"},
        context_id="prometheus:arithmetic:affine:v1",
    )


def _record_payload(record: ExperimentRecord) -> dict:
    return {
        "proposal_id": record.proposal_id,
        "operation": record.action.operation,
        "inputs": dict(record.action.inputs),
        "step": record.step,
        "predicted_outcomes": [
            {
                "output": dict(item.output),
                "probability": item.probability,
                "supporting_hypotheses": list(item.supporting_hypotheses),
            }
            for item in record.predicted_outcomes
        ],
        "observed_output": dict(record.observed_output),
        "surviving_hypothesis_indices": list(record.surviving_hypothesis_indices),
        "eliminated_hypothesis_indices": list(record.eliminated_hypothesis_indices),
        "misspecified": record.misspecified,
    }


def _seal_report(report: dict) -> dict:
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    report["artifact_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return report


def run_affine_discovery(
    bundle: WorldBundle,
    registry: SQLiteGenomeRegistry,
    *,
    genome_id: str,
    environment_seed: int,
) -> DiscoveryOutcome:
    """Discover through the session first; evaluate/promote only afterward."""
    view = AgentWorldView.from_session(bundle.session)
    if environment_seed != bundle.session.spec.seed:
        raise ValueError("environment_seed does not match the orchestrator-owned world seed")
    trace = _discover_from_view(view)
    base = {
        "schema": "prometheus-discovery-report-v1",
        "experiment_id": f"PROMETHEUS-UNKNOWN-UNIVERSE-{bundle.session.spec.world_id}",
        "world_id": bundle.session.spec.world_id,
        "environment_kind": view.kind,
        "environment_seed": environment_seed,
        "discovery_agent": "active-experimentalist-finite-hypothesis-elimination-v1",
        "agent_visible_metadata": {
            "description": view.description,
            "allowed_operations": list(view.allowed_operations),
            "max_actions": view.max_actions,
        },
        "hypothesis_count_initial": trace.hypothesis_count_initial,
        "hypothesis_count_remaining": trace.hypothesis_count_remaining,
        "experiment_count": len(trace.records),
        "experiments": [_record_payload(item) for item in trace.records],
        "discovery_status": trace.status,
        "ground_truth_access": "orchestrator-only-after-discovery",
    }
    if trace.selected_hypothesis is None:
        return DiscoveryOutcome(_seal_report(base), None)

    program = compile_affine_hypothesis(trace.selected_hypothesis)
    compiler = MechanismCompiler()
    compilation = compiler.validate(program)
    if not compilation.valid:
        base["compilation"] = {"valid": False, "errors": list(compilation.errors)}
        return DiscoveryOutcome(_seal_report(base), None)

    # The evaluator is intentionally first touched after the agent has finished.
    evaluation = bundle.evaluator.evaluate_program(program)
    falsification = MechanismFalsifier().run(bundle.evaluator, program)
    base.update({
        "discovered_hypothesis": {
            "family": trace.selected_hypothesis.family,
            "parameters": dict(trace.selected_hypothesis.parameters),
        },
        "mechanism": {
            "program_id": program.program_id,
            "program_sha256": program_sha256(program),
            "inputs": list(program.inputs),
            "input_types": dict(program.input_types),
            "outputs": list(program.outputs),
            "output_types": dict(program.output_types),
            "preconditions": [
                {"name": item.name, "minimum": item.minimum, "maximum": item.maximum}
                for item in program.preconditions
            ],
        },
        "compilation": {
            "valid": compilation.valid,
            "node_count": compilation.node_count,
            "max_depth": compilation.max_depth,
            "errors": list(compilation.errors),
        },
        "heldout_evaluation": {
            "passed": evaluation.passed,
            "score": evaluation.score,
            "case_count": evaluation.case_count,
            "mismatch_count": evaluation.mismatch_count,
        },
        "falsification": {
            "evaluator_id": falsification.evaluator_id,
            "total_cases": falsification.total_cases,
            "passed_cases": falsification.passed_cases,
            "counterexamples": list(falsification.counterexamples),
            "survived_sampled_tests": falsification.survived_sampled_tests,
            "evidence_sha256": falsification.evidence_sha256,
            "scope_note": "survival of the sealed finite holdout is not universal proof",
        },
    })

    genome_status = None
    if evaluation.passed and falsification.survived_sampled_tests:
        genome = create_candidate_genome(
            genome_id,
            program,
            provenance={
                "world_id": bundle.session.spec.world_id,
                "environment_seed": str(environment_seed),
                "discovery_method": "active_experimentalist_finite_hypothesis_elimination-v1",
                "discovery_agent": "deterministic-algorithmic-agent",
            },
            evidence_refs=(
                f"experiment://{bundle.session.spec.world_id}/discovery",
                f"evaluator://{falsification.evaluator_id}/{falsification.evidence_sha256}",
            ),
            invariants=("integer affine mapping within declared input bounds",),
            failure_boundaries=(
                "only arithmetic affine mechanisms are in this discovery prior",
                "finite sealed holdout does not establish universal correctness",
            ),
            counterexamples=falsification.counterexamples,
        )
        registry.register(genome)
        receipt = VerificationReceipt(
            verifier_id=falsification.evaluator_id,
            evidence_digest=falsification.evidence_sha256,
            heldout_cases=falsification.total_cases,
            passed_cases=falsification.passed_cases,
            falsification_cases=falsification.total_cases,
            passed=falsification.survived_sampled_tests,
            independent=True,
            verified_at=datetime.now(timezone.utc).isoformat(),
        )
        verified = registry.verify(genome_id, receipt)
        genome_status = verified.verification_status
        base["genome"] = {
            "genome_id": verified.genome_id,
            "version": verified.version,
            "mechanism_sha256": verified.mechanism_sha256,
            "verification_status": verified.verification_status.value,
            "verification_evidence_sha256": receipt.evidence_digest,
        }
    else:
        base["genome"] = {"verification_status": "NOT_PROMOTED"}

    # Evaluator-only audit data is kept in a separate report section and never
    # supplied to the discovery view or the experimentalist.
    base["evaluator_only_audit"] = bundle.evaluator.audit_metadata()
    return DiscoveryOutcome(_seal_report(base), genome_status)
