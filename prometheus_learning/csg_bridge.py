"""Fail-closed bridge from independently verified integer CSG genomes to rational learning.

A source genome's verification receipt is checked, but import NEVER promotes the
rational mechanism. The target registry creates a fresh CANDIDATE that must pass
its own exact-rational held-out and falsification gates.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from agix_xat.prometheus.genomes import GenomeStatus as CSGStatus, SQLiteGenomeRegistry
from .compat import import_legacy_integer_program
from .registry import RationalGenomeRegistry, GenomeStatus as RationalStatus

@dataclass(frozen=True)
class CSGImportReceipt:
    source_genome_id: str
    source_version: int
    source_mechanism_digest: str
    target_mechanism_id: str
    target_version: int
    target_status: str
    target_digest: str
    source_verification_digest: str

def import_verified_csg_genome(source_database: str | Path, target_database: str | Path,
                               genome_id: str, version: int | None = None) -> CSGImportReceipt:
    """Import an independently verified CSG program as a rational CANDIDATE."""
    source=SQLiteGenomeRegistry(source_database)
    target=RationalGenomeRegistry(target_database)
    try:
        genome=source.get(genome_id,version)
        if genome is None:
            raise KeyError(f"CSG genome not found: {genome_id}")
        receipt=genome.verification_receipt
        if genome.verification_status not in {CSGStatus.VERIFIED,CSGStatus.TRANSFERRED,CSGStatus.TRUSTED}:
            raise ValueError("source CSG genome must be independently verified before import")
        if receipt is None or not receipt.passed or not receipt.independent:
            raise ValueError("source CSG verification receipt is missing or not independent")
        if receipt.passed_cases != receipt.heldout_cases or receipt.heldout_cases < 1 or receipt.falsification_cases < 1:
            raise ValueError("source CSG receipt does not contain complete held-out and falsification evidence")
        if len(receipt.evidence_digest)!=64:
            raise ValueError("source CSG evidence digest is malformed")
        mechanism=import_legacy_integer_program(
            genome.program,
            provenance={
                "source_system":"agix_xat.prometheus",
                "source_genome_id":genome.genome_id,
                "source_genome_version":str(genome.version),
                "source_genome_digest":genome.mechanism_sha256,
                "source_verifier_id":receipt.verifier_id,
                "source_evidence_digest":receipt.evidence_digest,
            },
            invariants=tuple(genome.invariants),
            failure_boundaries=tuple(genome.failure_boundaries),
        )
        # Registration deliberately starts a new rational candidate lifecycle.
        digest=target.register(mechanism)
        saved=target.get(mechanism.mechanism_id)
        if saved is None or saved["status"] != RationalStatus.CANDIDATE.value:
            raise RuntimeError("rational import did not persist as a candidate")
        return CSGImportReceipt(
            source_genome_id=genome.genome_id,
            source_version=genome.version,
            source_mechanism_digest=genome.mechanism_sha256,
            target_mechanism_id=mechanism.mechanism_id,
            target_version=1,
            target_status=RationalStatus.CANDIDATE.value,
            target_digest=digest,
            source_verification_digest=receipt.evidence_digest,
        )
    finally:
        source.close()
        target.close()
