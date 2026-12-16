import hashlib
import sqlite3

import pytest

from agix_xat.prometheus.genomes import (
    CausalSkillGenome,
    GenomeIntegrityError,
    GenomePromotionError,
    GenomeStatus,
    SQLiteGenomeRegistry,
    TransferReceipt,
    VerificationReceipt,
    create_candidate_genome,
)
from agix_xat.prometheus.mechanisms import Expression, InputBound, MechanismProgram


def _program():
    return MechanismProgram(
        program_id="affine_rule",
        inputs=("x",),
        outputs={
            "y": Expression.binary(
                "add",
                Expression.binary(
                    "mul", Expression.constant(3), Expression.input("x")
                ),
                Expression.constant(2),
            )
        },
        preconditions=(InputBound("x", -100, 100),),
    )


def _candidate():
    return create_candidate_genome(
        "genome-affine-001",
        _program(),
        provenance={"world": "arithmetic-seed-17", "discovery": "active-experiment-1"},
        evidence_refs=("experiment://run-1",),
        invariants=("integer output",),
        failure_boundaries=("input outside [-100, 100]",),
    )


def _verification_receipt():
    return VerificationReceipt(
        verifier_id="independent-test-evaluator-v1",
        evidence_digest=hashlib.sha256(b"heldout-and-counterfactual-evidence").hexdigest(),
        heldout_cases=8,
        passed_cases=8,
        falsification_cases=4,
        passed=True,
        independent=True,
        verified_at="2026-12-16T10:00:00+00:00",
    )


def test_candidate_genome_is_content_addressed_and_starts_unverified(tmp_path):
    registry = SQLiteGenomeRegistry(tmp_path / "genomes.sqlite3")
    genome = _candidate()
    saved = registry.register(genome)
    loaded = registry.get(genome.genome_id)
    assert saved.verification_status is GenomeStatus.CANDIDATE
    assert loaded == genome
    assert loaded.mechanism_sha256 == genome.mechanism_sha256
    assert registry.versions(genome.genome_id) == (1,)
    registry.close()


def test_genome_promotion_requires_independent_heldout_and_counterfactual_evidence(tmp_path):
    registry = SQLiteGenomeRegistry(tmp_path / "genomes.sqlite3")
    registry.register(_candidate())
    invalid = VerificationReceipt(
        verifier_id="",
        evidence_digest="not-a-digest",
        heldout_cases=0,
        passed_cases=0,
        falsification_cases=0,
        passed=False,
        independent=False,
        verified_at="",
    )
    with pytest.raises(GenomePromotionError):
        registry.verify("genome-affine-001", invalid)

    verified = registry.verify("genome-affine-001", _verification_receipt())
    assert verified.version == 2
    assert verified.verification_status is GenomeStatus.VERIFIED
    assert registry.versions("genome-affine-001") == (1, 2)
    assert registry.get("genome-affine-001", 1).verification_status is GenomeStatus.CANDIDATE
    registry.close()


def test_cross_model_transfer_requires_verified_genome_fresh_session_and_control_gain(tmp_path):
    registry = SQLiteGenomeRegistry(tmp_path / "genomes.sqlite3")
    registry.register(_candidate())
    with pytest.raises(GenomePromotionError, match="only independently verified"):
        registry.mark_transferred(
            "genome-affine-001",
            TransferReceipt(
                donor_model="model-a", receiver_model="model-b",
                fresh_session=True, control_gain=0.2,
                evidence_digest=hashlib.sha256(b"x").hexdigest(),
                passed=True, transferred_at="2026-12-16T10:00:00+00:00",
            ),
        )
    registry.verify("genome-affine-001", _verification_receipt())
    transferred = registry.mark_transferred(
        "genome-affine-001",
        TransferReceipt(
            donor_model="model-a", receiver_model="model-b",
            fresh_session=True, control_gain=0.2,
            evidence_digest=hashlib.sha256(b"transfer").hexdigest(),
            passed=True, transferred_at="2026-12-16T10:00:00+00:00",
        ),
    )
    assert transferred.version == 3
    assert transferred.verification_status is GenomeStatus.TRANSFERRED
    assert transferred.transfer_receipt.receiver_model == "model-b"
    registry.close()


def test_genome_lifecycle_is_append_only_and_survives_restart(tmp_path):
    database = tmp_path / "genomes.sqlite3"
    registry = SQLiteGenomeRegistry(database)
    registry.register(_candidate())
    registry.verify("genome-affine-001", _verification_receipt())
    quarantined = registry.quarantine("genome-affine-001", "adversarial counterexample")
    assert quarantined.version == 3
    assert quarantined.verification_status is GenomeStatus.QUARANTINED
    registry.close()

    reopened = SQLiteGenomeRegistry(database)
    assert reopened.versions("genome-affine-001") == (1, 2, 3)
    latest = reopened.get("genome-affine-001")
    assert latest.verification_status is GenomeStatus.QUARANTINED
    assert "QUARANTINED: adversarial counterexample" in latest.failure_boundaries
    assert reopened.get("genome-affine-001", 1).verification_status is GenomeStatus.CANDIDATE
    reopened.close()


def test_genome_record_tampering_is_detected(tmp_path):
    database = tmp_path / "tamper.sqlite3"
    registry = SQLiteGenomeRegistry(database)
    registry.register(_candidate())
    registry.close()

    connection = sqlite3.connect(database)
    row = connection.execute(
        "SELECT payload FROM genome_versions WHERE genome_id = ? AND version = 1",
        ("genome-affine-001",),
    ).fetchone()
    payload = row[0].replace('"candidate"', '"trusted"')
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        connection.execute(
            "UPDATE genome_versions SET payload = ? WHERE genome_id = ? AND version = 1",
            (payload, "genome-affine-001"),
        )
    connection.close()

    reopened = SQLiteGenomeRegistry(database)
    intact = reopened.get("genome-affine-001")
    assert intact is not None
    assert intact.verification_status is GenomeStatus.CANDIDATE
    reopened.close()


def test_genome_versions_cannot_be_overwritten_or_registered_as_preverified(tmp_path):
    registry = SQLiteGenomeRegistry(tmp_path / "genomes.sqlite3")
    candidate = _candidate()
    registry.register(candidate)
    with pytest.raises(ValueError, match="already exists"):
        registry.register(candidate)
    forged = CausalSkillGenome(
        genome_id="forged",
        version=1,
        program=_program(),
        mechanism_sha256=candidate.mechanism_sha256,
        invariants=(),
        evidence_refs=(),
        counterexamples=(),
        failure_boundaries=(),
        provenance={"source": "model"},
        verification_status=GenomeStatus.TRUSTED,
        created_at="2026-12-16T10:00:00+00:00",
    )
    with pytest.raises(ValueError, match="begin as candidates"):
        registry.register(forged)
    registry.close()


def test_quarantine_and_retirement_require_reasons_and_are_irreversible(tmp_path):
    registry = SQLiteGenomeRegistry(tmp_path / "genomes.sqlite3")
    registry.register(_candidate())
    with pytest.raises(ValueError, match="reason"):
        registry.quarantine("genome-affine-001", "")
    registry.quarantine("genome-affine-001", "counterexample found")
    retired = registry.retire("genome-affine-001", "superseded")
    assert retired.version == 3
    assert retired.verification_status is GenomeStatus.RETIRED
    with pytest.raises(GenomePromotionError):
        registry.quarantine("genome-affine-001", "late quarantine")
    registry.close()


def test_candidate_genome_requires_provenance_and_valid_program():
    with pytest.raises(ValueError, match="provenance"):
        create_candidate_genome("missing-provenance", _program(), provenance={})
    invalid = MechanismProgram(
        program_id="invalid",
        inputs=("x",),
        outputs={"y": Expression("exec", value="print(1)")},
    )
    with pytest.raises(ValueError, match="invalid mechanism"):
        create_candidate_genome("invalid-mechanism", invalid, provenance={"source": "test"})
