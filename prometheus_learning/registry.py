"""Append-only SQLite persistence and test-gated rational mechanism reuse."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Mapping, Sequence

from .mechanisms import (
    MechanismExecutionError, RationalMechanism, RationalMechanismCompiler,
    mechanism_payload, mechanism_sha256,
)


class GenomeStatus(str, Enum):
    CANDIDATE = "CANDIDATE"
    VALIDATED = "VALIDATED"
    QUARANTINED = "QUARANTINED"
    RETIRED = "RETIRED"


@dataclass(frozen=True)
class ValidationReport:
    mechanism_id: str
    version: int
    status: GenomeStatus
    passed_cases: int
    total_cases: int
    falsification_cases: int
    evidence_digest: str
    failures: tuple[str, ...] = ()


class RegistryIntegrityError(RuntimeError):
    pass


class RationalGenomeRegistry:
    """SQLite append-only event chain; updates are represented by new versions."""

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database != ":memory:":
            Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._connection = sqlite3.connect(self.database, check_same_thread=False, isolation_level=None, timeout=15)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys=ON")
        self._connection.execute("PRAGMA trusted_schema=OFF")
        self._connection.execute("PRAGMA synchronous=FULL")
        self._connection.execute("PRAGMA busy_timeout=15000")
        if self.database != ":memory:":
            self._connection.execute("PRAGMA journal_mode=WAL")
        self._connection.executescript("""
        CREATE TABLE IF NOT EXISTS rational_genome_versions(
          mechanism_id TEXT NOT NULL, version INTEGER NOT NULL, payload TEXT NOT NULL,
          status TEXT NOT NULL, mechanism_digest TEXT NOT NULL, previous_record_digest TEXT,
          evidence_digest TEXT, created_at TEXT NOT NULL, record_digest TEXT NOT NULL,
          PRIMARY KEY(mechanism_id, version)
        );
        CREATE TRIGGER IF NOT EXISTS rational_genome_no_update
        BEFORE UPDATE ON rational_genome_versions BEGIN
          SELECT RAISE(ABORT, 'rational genome registry is append-only');
        END;
        CREATE TRIGGER IF NOT EXISTS rational_genome_no_delete
        BEFORE DELETE ON rational_genome_versions BEGIN
          SELECT RAISE(ABORT, 'rational genome registry is append-only');
        END;
        """)

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    @staticmethod
    def _digest(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def _rows(self, mechanism_id: str):
        rows = self._connection.execute(
            "SELECT * FROM rational_genome_versions WHERE mechanism_id=? ORDER BY version",
            (mechanism_id,),
        ).fetchall()
        previous = None
        for expected, row in enumerate(rows, 1):
            if row["version"] != expected:
                raise RegistryIntegrityError("mechanism version sequence has a gap")
            payload = json.loads(row["payload"])
            if payload.get("mechanism_id") != mechanism_id or payload.get("version") != row["version"]:
                raise RegistryIntegrityError("record identity does not match its indexed version")
            canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            if self._digest(canonical) != row["mechanism_digest"]:
                raise RegistryIntegrityError("mechanism payload digest mismatch")
            if row["previous_record_digest"] != previous:
                raise RegistryIntegrityError("append-only record chain mismatch")
            record = {
                "mechanism_id": row["mechanism_id"], "version": row["version"],
                "status": row["status"], "mechanism_digest": row["mechanism_digest"],
                "previous_record_digest": row["previous_record_digest"],
                "evidence_digest": row["evidence_digest"], "created_at": row["created_at"],
            }
            raw = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            if self._digest(raw) != row["record_digest"]:
                raise RegistryIntegrityError("registry record checksum mismatch")
            previous = row["record_digest"]
        return rows

    def _append(self, mechanism: RationalMechanism, status: GenomeStatus, evidence_digest: str | None = None) -> None:
        payload = mechanism_payload(mechanism)
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        mechanism_digest = self._digest(canonical)
        created_at = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self._connection.execute("BEGIN IMMEDIATE")
            try:
                rows = self._rows(mechanism.mechanism_id)
                expected_version = len(rows) + 1
                if mechanism.version != expected_version:
                    raise ValueError(f"expected mechanism version {expected_version}")
                previous = rows[-1]["record_digest"] if rows else None
                if not rows and status is not GenomeStatus.CANDIDATE:
                    raise ValueError("new mechanisms must begin as candidates")
                if rows:
                    previous_status = GenomeStatus(rows[-1]["status"])
                    allowed = {
                        GenomeStatus.VALIDATED: {GenomeStatus.CANDIDATE},
                        GenomeStatus.QUARANTINED: {GenomeStatus.CANDIDATE},
                        GenomeStatus.RETIRED: {GenomeStatus.VALIDATED, GenomeStatus.QUARANTINED},
                    }
                    if previous_status not in allowed.get(status, set()):
                        raise ValueError(f"invalid mechanism lifecycle transition: {previous_status.value} -> {status.value}")
                record = {
                    "mechanism_id": mechanism.mechanism_id, "version": mechanism.version,
                    "status": status.value, "mechanism_digest": mechanism_digest,
                    "previous_record_digest": previous, "evidence_digest": evidence_digest,
                    "created_at": created_at,
                }
                record_digest = self._digest(json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
                self._connection.execute(
                    "INSERT INTO rational_genome_versions VALUES(?,?,?,?,?,?,?,?,?)",
                    (mechanism.mechanism_id, mechanism.version, canonical, status.value,
                     mechanism_digest, previous, evidence_digest, created_at, record_digest),
                )
                self._connection.execute("COMMIT")
            except Exception:
                self._connection.execute("ROLLBACK")
                raise

    def register(self, mechanism: RationalMechanism) -> str:
        errors = RationalMechanismCompiler().validate(mechanism)
        if errors:
            raise ValueError("invalid mechanism: " + "; ".join(errors))
        if mechanism.version != 1:
            raise ValueError("new mechanisms must begin at version 1")
        if mechanism.parent_id:
            parent = self.get(mechanism.parent_id)
            if parent is None or parent["status"] != GenomeStatus.VALIDATED.value:
                raise ValueError("mechanism evolution requires an existing validated parent")
        self._append(mechanism, GenomeStatus.CANDIDATE)
        return mechanism_sha256(mechanism)

    def get(self, mechanism_id: str, version: int | None = None) -> dict | None:
        with self._lock:
            rows = self._rows(mechanism_id)
            if not rows:
                return None
            row = rows[-1] if version is None else next((r for r in rows if r["version"] == version), None)
            if row is None:
                return None
            return {
                "mechanism": json.loads(row["payload"]), "status": row["status"],
                "mechanism_digest": row["mechanism_digest"], "evidence_digest": row["evidence_digest"],
                "record_digest": row["record_digest"], "created_at": row["created_at"],
                "version": row["version"],
            }

    def list(self) -> list[dict]:
        with self._lock:
            ids = [r["mechanism_id"] for r in self._connection.execute(
                "SELECT mechanism_id, MAX(version) AS version FROM rational_genome_versions GROUP BY mechanism_id ORDER BY mechanism_id"
            )]
            return [self.get(item["mechanism_id"]) for item in ids]

    def validate(
        self,
        mechanism_id: str,
        heldout_cases: Sequence[Mapping],
        falsification_cases: Sequence[Mapping],
    ) -> ValidationReport:
        current = self.get(mechanism_id)
        if current is None:
            raise KeyError(mechanism_id)
        if current["status"] != GenomeStatus.CANDIDATE.value:
            raise ValueError("only candidate mechanisms can be validated")
        if not heldout_cases or not falsification_cases:
            raise ValueError("held-out and falsification cases are both required")
        if len(heldout_cases) > 4096 or len(falsification_cases) > 4096:
            raise ValueError("validation corpus exceeds the 4096-case limit")
        mechanism = self._decode(current["mechanism"])
        compiler = RationalMechanismCompiler()
        failures: list[str] = []
        passed = 0
        observations = []
        for index, case in enumerate(heldout_cases):
            if not isinstance(case, Mapping) or not isinstance(case.get("inputs"), Mapping) or not isinstance(case.get("expected"), Mapping):
                failures.append(f"heldout[{index}] malformed test case")
                observations.append({"kind": "heldout", "error": "malformed_case"})
                continue
            if len(case["inputs"]) > 64 or len(case["expected"]) > 32:
                failures.append(f"heldout[{index}] exceeds interface limits")
                observations.append({"kind": "heldout", "error": "interface_limit"})
                continue
            try:
                actual = compiler.execute(mechanism, case["inputs"])
                expected = {str(k): str(v) for k, v in case["expected"].items()}
                if actual != expected:
                    failures.append(f"heldout[{index}] output mismatch")
                else:
                    passed += 1
                observations.append({"kind": "heldout", "inputs": {str(k): str(v) for k, v in case["inputs"].items()}, "expected": expected, "actual": actual})
            except (KeyError, TypeError, ValueError) as exc:
                failures.append(f"heldout[{index}] execution error: {type(exc).__name__}")
                observations.append({"kind": "heldout", "error": type(exc).__name__})
        falsification_passed = 0
        for index, case in enumerate(falsification_cases):
            if not isinstance(case, Mapping) or not isinstance(case.get("inputs"), Mapping) or len(case["inputs"]) > 64:
                failures.append(f"falsification[{index}] malformed test case")
                observations.append({"kind": "falsification", "result": "malformed"})
                continue
            try:
                compiler.execute(mechanism, case["inputs"])
                failures.append(f"falsification[{index}] expected rejection but execution succeeded")
                observations.append({"kind": "falsification", "result": "unexpected_success"})
            except MechanismExecutionError as exc:
                falsification_passed += 1
                observations.append({"kind": "falsification", "result": "rejected", "error": str(exc)})
            except (KeyError, TypeError) as exc:
                failures.append(f"falsification[{index}] malformed test case")
                observations.append({"kind": "falsification", "result": "malformed", "error": type(exc).__name__})
        evidence = json.dumps(observations, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        evidence_digest = self._digest(evidence)
        status = GenomeStatus.VALIDATED if not failures and passed == len(heldout_cases) and falsification_passed == len(falsification_cases) else GenomeStatus.QUARANTINED
        next_mechanism = self._decode(current["mechanism"], version=current["version"] + 1)
        self._append(next_mechanism, status, evidence_digest)
        return ValidationReport(
            mechanism_id, next_mechanism.version, status, passed, len(heldout_cases),
            falsification_passed, evidence_digest, tuple(failures),
        )

    def retire(self, mechanism_id: str, reason: str) -> dict:
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 2000:
            raise ValueError("a non-empty retirement reason of at most 2000 characters is required")
        current = self.get(mechanism_id)
        if current is None:
            raise KeyError(mechanism_id)
        if current["status"] not in {GenomeStatus.VALIDATED.value, GenomeStatus.QUARANTINED.value}:
            raise ValueError("only validated or quarantined mechanisms can be retired")
        mechanism = self._decode(current["mechanism"], version=current["version"] + 1)
        payload = mechanism_payload(mechanism)
        payload["failure_boundaries"] = list(payload["failure_boundaries"]) + [f"RETIRED: {reason}"]
        mechanism = RationalMechanism(
            mechanism_id=mechanism.mechanism_id, version=mechanism.version,
            parent_id=mechanism.parent_id, inputs=mechanism.inputs, outputs=mechanism.outputs,
            bounds=mechanism.bounds, assumptions=mechanism.assumptions,
            invariants=mechanism.invariants, failure_boundaries=tuple(payload["failure_boundaries"]),
            counterexamples=mechanism.counterexamples, provenance=mechanism.provenance,
        )
        self._append(mechanism, GenomeStatus.RETIRED, current.get("evidence_digest"))
        return self.get(mechanism_id)

    @staticmethod
    def _decode(payload: Mapping, version: int | None = None) -> RationalMechanism:
        from .mechanisms import RationalExpression, RationalInputBound
        def expression(item):
            return RationalExpression(
                op=item["op"], value=item.get("value"),
                left=expression(item["left"]) if item.get("left") else None,
                right=expression(item["right"]) if item.get("right") else None,
            )
        return RationalMechanism(
            mechanism_id=payload["mechanism_id"], version=version or payload["version"],
            parent_id=payload.get("parent_id"), inputs=tuple(payload["inputs"]),
            outputs={k: expression(v) for k, v in payload["outputs"].items()},
            bounds=tuple(RationalInputBound(**b) for b in payload.get("bounds", [])),
            assumptions=tuple(payload.get("assumptions", [])),
            invariants=tuple(payload.get("invariants", [])),
            failure_boundaries=tuple(payload.get("failure_boundaries", [])),
            counterexamples=tuple(payload.get("counterexamples", [])),
            provenance=dict(payload.get("provenance", {})),
        )

    def execute(self, mechanism_id: str, inputs: Mapping[str, object], *, allow_candidate: bool = False) -> dict[str, str]:
        current = self.get(mechanism_id)
        if current is None:
            raise KeyError(mechanism_id)
        if current["status"] != GenomeStatus.VALIDATED.value and not (
            allow_candidate and current["status"] == GenomeStatus.CANDIDATE.value
        ):
            raise ValueError("only validated mechanisms may be reused")
        return RationalMechanismCompiler().execute(self._decode(current["mechanism"]), inputs)
