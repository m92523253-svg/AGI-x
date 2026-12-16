"""Append-only Causal Skill Genome records and verification-gated registry."""
from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import threading
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Mapping, Sequence

from .mechanisms import (
    Expression,
    InputBound,
    MechanismCompiler,
    MechanismProgram,
    program_payload,
    program_sha256,
)


class GenomeStatus(str, Enum):
    CANDIDATE = "candidate"
    VERIFIED = "verified"
    TRANSFERRED = "transferred"
    TRUSTED = "trusted"
    QUARANTINED = "quarantined"
    RETIRED = "retired"


@dataclass(frozen=True)
class VerificationReceipt:
    verifier_id: str
    evidence_digest: str
    heldout_cases: int
    passed_cases: int
    falsification_cases: int
    passed: bool
    independent: bool
    verified_at: str


@dataclass(frozen=True)
class TransferReceipt:
    donor_model: str
    receiver_model: str
    fresh_session: bool
    control_gain: float
    evidence_digest: str
    passed: bool
    transferred_at: str


@dataclass(frozen=True)
class CausalSkillGenome:
    genome_id: str
    version: int
    program: MechanismProgram
    mechanism_sha256: str
    invariants: tuple[str, ...]
    evidence_refs: tuple[str, ...]
    counterexamples: tuple[Mapping[str, object], ...]
    failure_boundaries: tuple[str, ...]
    provenance: Mapping[str, str]
    verification_status: GenomeStatus = GenomeStatus.CANDIDATE
    parent_genome_id: str | None = None
    verification_receipt: VerificationReceipt | None = None
    transfer_receipt: TransferReceipt | None = None
    previous_record_sha256: str | None = None
    created_at: str = ""


class GenomeIntegrityError(RuntimeError):
    pass


class GenomePromotionError(ValueError):
    pass


def _expression_from_payload(value: Mapping) -> Expression:
    return Expression(
        op=value["op"],
        value=value.get("value"),
        left=_expression_from_payload(value["left"]) if value.get("left") else None,
        right=_expression_from_payload(value["right"]) if value.get("right") else None,
    )


def _program_from_payload(value: Mapping) -> MechanismProgram:
    return MechanismProgram(
        program_id=value["program_id"],
        version=value["version"],
        inputs=tuple(value["inputs"]),
        outputs={
            name: _expression_from_payload(expression)
            for name, expression in value["outputs"].items()
        },
        preconditions=tuple(
            InputBound(
                name=item["name"],
                minimum=item["minimum"],
                maximum=item["maximum"],
            )
            for item in value.get("preconditions", [])
        ),
        input_types=dict(value.get("input_types", {})),
        output_types=dict(value.get("output_types", {})),
        context_id=value.get("context_id", "unspecified"),
    )


def _receipt_dict(receipt):
    if receipt is None:
        return None
    if isinstance(receipt, VerificationReceipt):
        return {
            "verifier_id": receipt.verifier_id,
            "evidence_digest": receipt.evidence_digest,
            "heldout_cases": receipt.heldout_cases,
            "passed_cases": receipt.passed_cases,
            "falsification_cases": receipt.falsification_cases,
            "passed": receipt.passed,
            "independent": receipt.independent,
            "verified_at": receipt.verified_at,
        }
    return {
        "donor_model": receipt.donor_model,
        "receiver_model": receipt.receiver_model,
        "fresh_session": receipt.fresh_session,
        "control_gain": receipt.control_gain,
        "evidence_digest": receipt.evidence_digest,
        "passed": receipt.passed,
        "transferred_at": receipt.transferred_at,
    }


def _genome_payload(genome: CausalSkillGenome) -> dict:
    return {
        "genome_id": genome.genome_id,
        "version": genome.version,
        "program": program_payload(genome.program),
        "mechanism_sha256": genome.mechanism_sha256,
        "invariants": list(genome.invariants),
        "evidence_refs": list(genome.evidence_refs),
        "counterexamples": [dict(item) for item in genome.counterexamples],
        "failure_boundaries": list(genome.failure_boundaries),
        "provenance": dict(genome.provenance),
        "verification_status": genome.verification_status.value,
        "parent_genome_id": genome.parent_genome_id,
        "verification_receipt": _receipt_dict(genome.verification_receipt),
        "transfer_receipt": _receipt_dict(genome.transfer_receipt),
        "previous_record_sha256": genome.previous_record_sha256,
        "created_at": genome.created_at,
    }


def _genome_from_payload(payload: Mapping) -> CausalSkillGenome:
    verification = payload.get("verification_receipt")
    transfer = payload.get("transfer_receipt")
    return CausalSkillGenome(
        genome_id=payload["genome_id"],
        version=payload["version"],
        program=_program_from_payload(payload["program"]),
        mechanism_sha256=payload["mechanism_sha256"],
        invariants=tuple(payload.get("invariants", [])),
        evidence_refs=tuple(payload.get("evidence_refs", [])),
        counterexamples=tuple(payload.get("counterexamples", [])),
        failure_boundaries=tuple(payload.get("failure_boundaries", [])),
        provenance=dict(payload.get("provenance", {})),
        verification_status=GenomeStatus(payload["verification_status"]),
        parent_genome_id=payload.get("parent_genome_id"),
        verification_receipt=(
            VerificationReceipt(**verification) if verification else None
        ),
        transfer_receipt=TransferReceipt(**transfer) if transfer else None,
        previous_record_sha256=payload.get("previous_record_sha256"),
        created_at=payload["created_at"],
    )


def create_candidate_genome(
    genome_id: str,
    program: MechanismProgram,
    *,
    provenance: Mapping[str, str],
    evidence_refs: Sequence[str] = (),
    invariants: Sequence[str] = (),
    failure_boundaries: Sequence[str] = (),
    counterexamples: Sequence[Mapping[str, object]] = (),
    parent_genome_id: str | None = None,
) -> CausalSkillGenome:
    compiler = MechanismCompiler()
    validation = compiler.validate(program)
    if not validation.valid:
        raise ValueError("cannot create genome from invalid mechanism: " + "; ".join(validation.errors))
    if not genome_id or len(genome_id) > 128:
        raise ValueError("genome_id must contain 1-128 characters")
    if not provenance or any(
        not isinstance(key, str) or not key.strip()
        or not isinstance(value, str) or not value.strip()
        for key, value in provenance.items()
    ):
        raise ValueError("genome provenance must contain non-empty string key/value pairs")
    return CausalSkillGenome(
        genome_id=genome_id,
        version=1,
        program=program,
        mechanism_sha256=program_sha256(program),
        invariants=tuple(str(item) for item in invariants),
        evidence_refs=tuple(str(item) for item in evidence_refs),
        counterexamples=tuple(dict(item) for item in counterexamples),
        failure_boundaries=tuple(str(item) for item in failure_boundaries),
        provenance=dict(provenance),
        verification_status=GenomeStatus.CANDIDATE,
        parent_genome_id=parent_genome_id,
        created_at=datetime.now(timezone.utc).isoformat(),
    )


class SQLiteGenomeRegistry:
    """Append-only SQLite registry; state changes create new genome versions."""

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database != ":memory:":
            Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._connection = sqlite3.connect(
            self.database, check_same_thread=False, isolation_level=None
        )
        self._connection.row_factory = sqlite3.Row
        self._connection.enable_load_extension(False)
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.execute("PRAGMA trusted_schema = OFF")
        self._connection.execute("PRAGMA synchronous = FULL")
        if self.database != ":memory:":
            self._connection.execute("PRAGMA journal_mode = WAL")
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS genome_versions (
                genome_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                payload TEXT NOT NULL,
                record_sha256 TEXT NOT NULL,
                created_at TEXT NOT NULL,
                PRIMARY KEY (genome_id, version)
            )
            """
        )
        self._connection.executescript(
            """
            CREATE TRIGGER IF NOT EXISTS genome_versions_no_update
            BEFORE UPDATE ON genome_versions
            BEGIN
                SELECT RAISE(ABORT, 'genome_versions is append-only');
            END;
            CREATE TRIGGER IF NOT EXISTS genome_versions_no_delete
            BEFORE DELETE ON genome_versions
            BEGIN
                SELECT RAISE(ABORT, 'genome_versions is append-only');
            END;
            """
        )

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    @staticmethod
    def _canonical_payload(genome: CausalSkillGenome) -> str:
        return json.dumps(
            _genome_payload(genome),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )

    def _verified_rows(self, genome_id: str):
        rows = self._connection.execute(
            "SELECT version, payload, record_sha256 FROM genome_versions "
            "WHERE genome_id = ? ORDER BY version",
            (genome_id,),
        ).fetchall()
        previous = None
        for expected_version, row in enumerate(rows, start=1):
            if row["version"] != expected_version:
                raise GenomeIntegrityError("genome version sequence is incomplete")
            digest = hashlib.sha256(row["payload"].encode("utf-8")).hexdigest()
            if digest != row["record_sha256"]:
                raise GenomeIntegrityError("genome record checksum mismatch")
            payload = json.loads(row["payload"])
            if payload.get("previous_record_sha256") != previous:
                raise GenomeIntegrityError("genome version chain mismatch")
            previous = digest
        return rows

    def register(self, genome: CausalSkillGenome) -> CausalSkillGenome:
        if genome.version != 1 or genome.previous_record_sha256 is not None:
            raise ValueError("new genome must begin at version 1")
        if genome.verification_status is not GenomeStatus.CANDIDATE:
            raise ValueError("new genomes must begin as candidates")
        validation = MechanismCompiler().validate(genome.program)
        if not validation.valid:
            raise ValueError("genome mechanism is invalid")
        if program_sha256(genome.program) != genome.mechanism_sha256:
            raise GenomeIntegrityError("mechanism checksum does not match program")
        payload = self._canonical_payload(genome)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        with self._lock:
            try:
                self._connection.execute(
                    "INSERT INTO genome_versions VALUES (?, ?, ?, ?, ?)",
                    (genome.genome_id, 1, payload, digest, genome.created_at),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("genome version already exists") from exc
        return genome

    def get(self, genome_id: str, version: int | None = None) -> CausalSkillGenome | None:
        with self._lock:
            rows = self._verified_rows(genome_id)
            if not rows:
                return None
            selected = rows[-1] if version is None else next(
                (row for row in rows if row["version"] == version), None
            )
            if selected is None:
                return None
            return _genome_from_payload(json.loads(selected["payload"]))

    def versions(self, genome_id: str) -> tuple[int, ...]:
        with self._lock:
            rows = self._verified_rows(genome_id)
            return tuple(row["version"] for row in rows)

    def verify(
        self,
        genome_id: str,
        receipt: VerificationReceipt,
    ) -> CausalSkillGenome:
        if (
            not receipt.verifier_id.strip()
            or not receipt.independent
            or not receipt.passed
            or receipt.heldout_cases < 1
            or receipt.passed_cases != receipt.heldout_cases
            or receipt.falsification_cases < 1
            or not re.fullmatch(r"[0-9a-f]{64}", receipt.evidence_digest)
        ):
            raise GenomePromotionError("verification receipt does not satisfy promotion gates")
        return self._append_transition(
            genome_id,
            GenomeStatus.VERIFIED,
            verification_receipt=receipt,
        )

    def mark_transferred(
        self,
        genome_id: str,
        receipt: TransferReceipt,
    ) -> CausalSkillGenome:
        if (
            not receipt.donor_model.strip()
            or not receipt.receiver_model.strip()
            or receipt.donor_model == receipt.receiver_model
            or not receipt.fresh_session
            or not receipt.passed
            or not math.isfinite(receipt.control_gain)
            or receipt.control_gain <= 0
            or not re.fullmatch(r"[0-9a-f]{64}", receipt.evidence_digest)
        ):
            raise GenomePromotionError("transfer receipt does not satisfy transfer gates")
        current = self.get(genome_id)
        if current is None or current.verification_status is not GenomeStatus.VERIFIED:
            raise GenomePromotionError("only independently verified genomes can be transferred")
        return self._append_transition(
            genome_id,
            GenomeStatus.TRANSFERRED,
            transfer_receipt=receipt,
        )

    def quarantine(self, genome_id: str, reason: str) -> CausalSkillGenome:
        if not reason.strip():
            raise ValueError("quarantine reason is required")
        current = self.get(genome_id)
        if current is None or current.verification_status in {
            GenomeStatus.QUARANTINED, GenomeStatus.RETIRED
        }:
            raise GenomePromotionError("genome cannot be quarantined from its current state")
        return self._append_transition(
            genome_id,
            GenomeStatus.QUARANTINED,
            failure_boundaries=current.failure_boundaries + (f"QUARANTINED: {reason}",),
        )

    def retire(self, genome_id: str, reason: str) -> CausalSkillGenome:
        if not reason.strip():
            raise ValueError("retirement reason is required")
        current = self.get(genome_id)
        if current is None or current.verification_status is GenomeStatus.RETIRED:
            raise GenomePromotionError("genome cannot be retired from its current state")
        return self._append_transition(
            genome_id,
            GenomeStatus.RETIRED,
            failure_boundaries=current.failure_boundaries + (f"RETIRED: {reason}",),
        )

    def _append_transition(
        self,
        genome_id: str,
        status: GenomeStatus,
        *,
        verification_receipt: VerificationReceipt | None = None,
        transfer_receipt: TransferReceipt | None = None,
        failure_boundaries: tuple[str, ...] | None = None,
    ) -> CausalSkillGenome:
        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                rows = self._verified_rows(genome_id)
                if not rows:
                    raise KeyError(genome_id)
                previous_row = rows[-1]
                current = _genome_from_payload(json.loads(previous_row["payload"]))
                allowed = {
                    GenomeStatus.VERIFIED: {GenomeStatus.CANDIDATE},
                    GenomeStatus.TRANSFERRED: {GenomeStatus.VERIFIED},
                    GenomeStatus.QUARANTINED: {
                        GenomeStatus.CANDIDATE, GenomeStatus.VERIFIED,
                        GenomeStatus.TRANSFERRED,
                    },
                    GenomeStatus.RETIRED: {
                        GenomeStatus.CANDIDATE, GenomeStatus.VERIFIED,
                        GenomeStatus.TRANSFERRED, GenomeStatus.QUARANTINED,
                    },
                }
                if current.verification_status not in allowed.get(status, set()):
                    raise GenomePromotionError("invalid genome lifecycle transition")
                updated = replace(
                    current,
                    version=current.version + 1,
                    verification_status=status,
                    verification_receipt=verification_receipt or current.verification_receipt,
                    transfer_receipt=transfer_receipt or current.transfer_receipt,
                    failure_boundaries=(
                        failure_boundaries if failure_boundaries is not None
                        else current.failure_boundaries
                    ),
                    previous_record_sha256=previous_row["record_sha256"],
                    created_at=datetime.now(timezone.utc).isoformat(),
                )
                payload = self._canonical_payload(updated)
                digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
                self._connection.execute(
                    "INSERT INTO genome_versions VALUES (?, ?, ?, ?, ?)",
                    (updated.genome_id, updated.version, payload, digest, updated.created_at),
                )
                self._connection.execute("COMMIT")
                return updated
            except Exception:
                self._connection.execute("ROLLBACK")
                raise
