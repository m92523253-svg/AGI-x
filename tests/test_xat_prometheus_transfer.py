import hashlib
import json
import random
from dataclasses import replace

import pytest

from agix_xat.adapter import ExecutionContext
from agix_xat.models import AgentResponse
from agix_xat.prometheus.genomes import (
    GenomeStatus,
    SQLiteGenomeRegistry,
    VerificationReceipt,
    create_candidate_genome,
)
from agix_xat.prometheus.mechanisms import Expression, MechanismCompiler, MechanismProgram
from agix_xat.prometheus.transfer import (
    TransferCondition,
    _program_from_payload,
    run_transfer_comparison,
    verify_transfer_report,
)
from agix_xat.prometheus.worlds import WorldKind, build_world


def _true_world_seed():
    for seed in range(10000):
        rng = random.Random(seed)
        multiplier = rng.randint(2, 7)
        offset = rng.randint(-9, 12)
        if multiplier == 3 and offset == 2:
            return seed
    raise AssertionError("deterministic fixture seed not found")


def _affine_program(program_id, multiplier, offset):
    return MechanismProgram(
        program_id=program_id,
        inputs=("x",),
        outputs={
            "y": Expression.binary(
                "add",
                Expression.binary(
                    "mul", Expression.constant(multiplier), Expression.input("x")
                ),
                Expression.constant(offset),
            )
        },
    )


class FakeTransferAdapter:
    adapter_id = "fake-provider"

    def __init__(self, model_id="model-b", model_digest="sha256:model-b-v1"):
        self.model_id = model_id
        self.model_digest = model_digest
        self.requests = []

    async def execute(self, request, context: ExecutionContext):
        self.requests.append(request)
        payload = json.loads(request.prompt)
        artifact = payload["genome"]
        if artifact is None:
            answer = 0
        else:
            program = _program_from_payload(artifact["program"])
            answer = MechanismCompiler().execute(
                program, {"x": payload["task"]["inputs"]["x"]}
            )["y"]
        return AgentResponse(
            output=json.dumps({"answer": answer}),
            metadata={
                "model_id": self.model_id,
                "model_digest": self.model_digest,
            },
        )


def _verified_genome(tmp_path, world_seed):
    program = _affine_program("true_affine", 3, 2)
    genome = create_candidate_genome(
        "transfer-genome-001",
        program,
        provenance={
            "model_id": "model-a",
            "discovery_method": "deterministic-test-fixture",
        },
        evidence_refs=("experiment://discovery-fixture",),
    )
    registry = SQLiteGenomeRegistry(tmp_path / "transfer-genomes.sqlite3")
    registry.register(genome)
    registry.verify(
        genome.genome_id,
        VerificationReceipt(
            verifier_id="independent-fixture-verifier",
            evidence_digest=hashlib.sha256(b"fixture-evidence").hexdigest(),
            heldout_cases=6,
            passed_cases=6,
            falsification_cases=4,
            passed=True,
            independent=True,
            verified_at="2026-12-16T10:00:00+00:00",
        ),
    )
    return registry, registry.get(genome.genome_id)


@pytest.mark.asyncio
async def test_cross_model_transfer_requires_fresh_sessions_and_beats_controls(tmp_path):
    world_seed = _true_world_seed()
    evaluator = build_world(WorldKind.ARITHMETIC, world_seed).evaluator
    registry, genome = _verified_genome(tmp_path, world_seed)
    adapter = FakeTransferAdapter()
    report = await run_transfer_comparison(
        adapter,
        genome,
        _affine_program("sham_affine", 2, 1),
        evaluator,
        seeds=(11, 23, 37),
        repetitions=1,
        suite_id="transfer-smoke-test",
    )
    assert report.passed is True
    assert report.donor_model_id == "model-a"
    assert report.receiver_model_id == "model-b"
    assert report.mean_scores[TransferCondition.VERIFIED_GENOME.value] == 1.0
    assert report.control_gain > 0
    assert len({item.session_id for item in report.attempts}) == len(report.attempts)
    assert len(adapter.requests) == 9
    verified = verify_transfer_report(report, evaluator)
    assert verified["passed"] is True
    assert report.transfer_receipt is not None
    transferred = registry.mark_transferred(genome.genome_id, report.transfer_receipt)
    assert transferred.verification_status is GenomeStatus.TRANSFERRED
    registry.close()


@pytest.mark.asyncio
async def test_transfer_report_rejects_hash_only_prompt_tampering(tmp_path):
    world_seed = _true_world_seed()
    evaluator = build_world(WorldKind.ARITHMETIC, world_seed).evaluator
    registry, genome = _verified_genome(tmp_path, world_seed)
    report = await run_transfer_comparison(
        FakeTransferAdapter(),
        genome,
        _affine_program("sham_affine", 2, 1),
        evaluator,
        seeds=(11, 23, 37),
    )
    original = report.attempts[0]
    attempts = tuple(
        replace(item, prompt_sha256="0" * 64) if item is original else item
        for item in report.attempts
    )
    tampered = replace(report, attempts=attempts)
    verification = verify_transfer_report(tampered, evaluator)
    assert verification["passed"] is False
    registry.close()


@pytest.mark.asyncio
async def test_transfer_report_rejects_prompt_and_matching_hash_tampering(tmp_path):
    world_seed = _true_world_seed()
    evaluator = build_world(WorldKind.ARITHMETIC, world_seed).evaluator
    registry, genome = _verified_genome(tmp_path, world_seed)
    report = await run_transfer_comparison(
        FakeTransferAdapter(),
        genome,
        _affine_program("sham_affine", 2, 1),
        evaluator,
        seeds=(11, 23, 37),
    )
    original = report.attempts[0]
    altered_prompt = original.prompt + " "
    altered_hash = hashlib.sha256(altered_prompt.encode("utf-8")).hexdigest()
    attempts = tuple(
        replace(item, prompt=altered_prompt, prompt_sha256=altered_hash)
        if item is original else item
        for item in report.attempts
    )
    tampered = replace(report, attempts=attempts)
    verification = verify_transfer_report(tampered, evaluator)
    assert verification["passed"] is False
    registry.close()


@pytest.mark.asyncio
async def test_same_model_identity_cannot_be_reported_as_cross_model_transfer(tmp_path):
    world_seed = _true_world_seed()
    evaluator = build_world(WorldKind.ARITHMETIC, world_seed).evaluator
    registry, genome = _verified_genome(tmp_path, world_seed)
    report = await run_transfer_comparison(
        FakeTransferAdapter(model_id="model-a"),
        genome,
        _affine_program("sham_affine", 2, 1),
        evaluator,
        seeds=(11, 23, 37),
    )
    assert report.passed is False
    assert report.transfer_receipt is None
    assert verify_transfer_report(report, evaluator)["passed"] is False
    registry.close()


@pytest.mark.asyncio
async def test_missing_model_digest_prevents_transfer_certificate(tmp_path):
    world_seed = _true_world_seed()
    evaluator = build_world(WorldKind.ARITHMETIC, world_seed).evaluator
    registry, genome = _verified_genome(tmp_path, world_seed)
    report = await run_transfer_comparison(
        FakeTransferAdapter(model_digest=""),
        genome,
        _affine_program("sham_affine", 2, 1),
        evaluator,
        seeds=(11, 23, 37),
    )
    assert report.passed is False
    assert report.transfer_receipt is None
    registry.close()


@pytest.mark.asyncio
async def test_transfer_rejects_unverified_genome_and_non_arithmetic_world(tmp_path):
    world_seed = _true_world_seed()
    registry = SQLiteGenomeRegistry(tmp_path / "unverified.sqlite3")
    genome = create_candidate_genome(
        "candidate-only",
        _affine_program("candidate", 3, 2),
        provenance={"model_id": "model-a"},
    )
    registry.register(genome)
    with pytest.raises(ValueError, match="verified genomes"):
        await run_transfer_comparison(
            FakeTransferAdapter(),
            genome,
            _affine_program("sham_affine", 2, 1),
            build_world(WorldKind.ARITHMETIC, world_seed).evaluator,
            seeds=(1, 2, 3),
        )
    registry.close()


@pytest.mark.asyncio
async def test_transfer_harness_rejects_non_arithmetic_evaluator(tmp_path):
    world_seed = _true_world_seed()
    registry, genome = _verified_genome(tmp_path, world_seed)
    with pytest.raises(ValueError, match="arithmetic worlds"):
        await run_transfer_comparison(
            FakeTransferAdapter(),
            genome,
            _affine_program("sham_affine", 2, 1),
            build_world(WorldKind.SEQUENCE, 9).evaluator,
            seeds=(11, 23, 37),
        )
    registry.close()
