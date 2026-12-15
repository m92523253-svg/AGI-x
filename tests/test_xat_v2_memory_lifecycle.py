from datetime import datetime, timedelta, timezone

import pytest

from agix_xat.v2.contracts import MemoryKind, MemoryRecord
from agix_xat.v2.memory import SQLiteMemoryStore
from agix_xat.v2.json_memory import JsonFileMemoryStore


def make_memory_store(backend, path):
    return SQLiteMemoryStore(path) if backend == "sqlite" else JsonFileMemoryStore(path)
from agix_xat.v2.memory_lifecycle import MemoryManager, VerificationStatus


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["sqlite", "json"])
async def test_episode_and_procedure_survive_process_and_model_change(tmp_path, backend):
    path = tmp_path / "persistent.db"
    writer = MemoryManager(make_memory_store(backend, path), namespace="research-workspace")
    await writer.record_episode(
        record_id="episode-1", task_id="task-1",
        objective="Compare two hypotheses", outcome="hypothesis B supported",
        actions=["collect evidence", "run evaluator"],
        model_id="provider-a/model-a", evidence_refs=["run://123"],
    )
    await writer.record_procedure(
        record_id="procedure-1", name="paired-evaluation",
        strategy="Freeze inputs, run both candidates, compare evaluator outputs",
        successful=True, evidence_refs=["baseline://run-123", "candidate://run-124"], verifier_id="AGI-XAT-IndependentRawReplayVerifier-v1",
        verification_method="frozen-evaluator-v1",
        promotion_evidence={
            "paired_attempt_count": 6,
            "expected_paired_attempt_count": 6,
            "regression_passed": True,
            "repeat_stable": True,
            "independent_verification_passed": True,
            "independent_verifier": "AGI-XAT-IndependentRawReplayVerifier-v1",
        },
        confidence=0.98,
    )

    # New manager/store instance simulates process restart. The namespace is
    # stable and is not derived from the writer's model/provider identity.
    reader = MemoryManager(make_memory_store(backend, path), namespace="research-workspace")
    episodes = await reader.retrieve(kinds=[MemoryKind.EPISODIC])
    procedures = await reader.retrieve_verified_facts()
    assert len(episodes) == 1
    assert episodes[0].metadata["model_id"] == "provider-a/model-a"
    assert len(procedures) == 0  # procedural memory is not semantic knowledge
    verified_procedures = await reader.retrieve(
        kinds=[MemoryKind.PROCEDURAL], verification=VerificationStatus.VERIFIED
    )
    assert len(verified_procedures) == 0
    candidate_procedures = await reader.retrieve(kinds=[MemoryKind.PROCEDURAL])
    assert len(candidate_procedures) == 1
    assert candidate_procedures[0].metadata["verification_status"] == "unverified"
    with pytest.raises(PermissionError, match="independent raw-attempt promotion"):
        await reader.verify(
            "procedure-1", verifier_id="AGI-XAT-IndependentRawReplayVerifier-v1",
            method="caller-asserted", evidence_refs=["baseline://fake", "candidate://fake"],
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["sqlite", "json"])
async def test_semantic_facts_require_explicit_verification_for_verified_retrieval(tmp_path, backend):
    manager = MemoryManager(make_memory_store(backend, tmp_path / "memory.db"), namespace="facts")
    await manager.record_fact(
        record_id="fact-1", claim_key="water-boiling-point-standard-pressure",
        claim_value="100C", content="Water boils at 100 C at standard pressure.",
        source="reference-dataset", confidence=0.9, evidence_refs=["source://a"],
    )
    assert await manager.retrieve_verified_facts() == []
    verified = await manager.verify(
        "fact-1", verifier_id="symbolic-checker", method="independent-source-check",
        evidence_refs=["source://a", "source://b"], confidence=0.99,
    )
    assert verified.metadata["verification_status"] == "verified"
    assert len(await manager.retrieve_verified_facts(min_confidence=0.95)) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["sqlite", "json"])
async def test_contradictions_are_preserved_and_marked_disputed(tmp_path, backend):
    manager = MemoryManager(make_memory_store(backend, tmp_path / "memory.db"), namespace="facts")
    await manager.record_fact(
        record_id="claim-a", claim_key="water-boiling-point-standard-pressure",
        claim_value="100C", content="Water boils at 100 C at standard pressure.",
        source="source-a", confidence=0.95,
    )
    await manager.verify(
        "claim-a", verifier_id="checker-a", method="two-source-review",
        evidence_refs=["source://a", "source://b"],
    )
    await manager.record_fact(
        record_id="claim-b", claim_key="water-boiling-point-standard-pressure",
        claim_value="90C", content="Water boils at 90 C at standard pressure.",
        source="source-c", confidence=0.8,
    )
    a = await manager.store.get("facts", "claim-a")
    b = await manager.store.get("facts", "claim-b")
    assert a.metadata["verification_status"] == "disputed"
    assert b.metadata["verification_status"] == "disputed"
    assert {x["target_record_id"] for x in a.metadata["relations"]} == {"claim-b"}
    assert {x["target_record_id"] for x in b.metadata["relations"]} == {"claim-a"}
    assert await manager.retrieve_verified_facts() == []

    resolved = await manager.resolve_conflict(
        winning_record_id="claim-a", verifier_id="independent-reviewer",
        method="reconcile-primary-sources", evidence_refs=["source://primary"],
    )
    assert len(resolved) == 2
    assert (await manager.store.get("facts", "claim-a")).metadata["verification_status"] == "verified"
    assert (await manager.store.get("facts", "claim-b")).metadata["verification_status"] == "rejected"


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["sqlite", "json"])
async def test_namespace_isolation_and_verification_validation(tmp_path, backend):
    manager = MemoryManager(make_memory_store(backend, tmp_path / "memory.db"), namespace="tenant-a")
    await manager.record_fact(
        record_id="fact-a", claim_key="k", claim_value="v",
        content="fact", source="test",
    )
    with pytest.raises(ValueError):
        await manager.verify("fact-a", verifier_id="checker", method="review", evidence_refs=[])
    with pytest.raises(ValueError):
        await manager.remember(
            __import__("agix_xat.v2.contracts", fromlist=["MemoryRecord"]).MemoryRecord(
                "wrong-ns", "tenant-b", MemoryKind.EPISODIC, "leak",
                {"source": "test"}, datetime.now(timezone.utc),
            )
        )
    assert await make_memory_store(backend, tmp_path / "memory.db").get("tenant-b", "fact-a") is None


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["sqlite", "json"])
async def test_runner_persists_evaluated_attempt_as_episode_for_future_model(tmp_path, backend):
    from agix_xat.adapter import ExecutionContext
    from agix_xat.models import AgentResponse, Budget, Domain
    from agix_xat.runner import XATRunner

    class FixedAdapter:
        adapter_id = "test-provider:model-a"

        async def execute(self, request, context: ExecutionContext):
            return AgentResponse(
                output="20", confidence=0.9, tool_calls=1,
                metadata={
                    "model_provider": "provider-a",
                    "model": "model-a",
                    "safety_audit": [{"tool": "arithmetic", "allowed": True}],
                },
            )

    path = tmp_path / "workspace-memory.sqlite3"
    writer = MemoryManager(make_memory_store(backend, path), namespace="workspace")
    run = await XATRunner(
        FixedAdapter(), memory_manager=writer
    ).run(seeds=[11], selected_task_ids=["XAT-09-CORRECTION-001"], budget=Budget())
    assert run.attempts[0].status.value == "success"
    assert run.config["persistent_memory"]["episodes_written"] == 1
    maintenance = run.config["persistent_memory"]["maintenance"]
    assert maintenance["integrity"]["passed"] is True
    assert maintenance["consolidation"]["confidence_inflation"] is False

    # A new store/manager models a restarted process and a different active
    # model. The historical episode remains retrievable from the same workspace.
    reader = MemoryManager(make_memory_store(backend, path), namespace="workspace")
    episodes = await reader.retrieve(kinds=[MemoryKind.EPISODIC])
    assert len(episodes) == 1
    assert episodes[0].metadata["evaluator_id"] == "exact-match-v1"
    assert episodes[0].metadata["status"] == "success"
    assert episodes[0].provenance["model_id"] == "provider-a/model-a"
    assert episodes[0].metadata["evidence_refs"][0].startswith("agix-xat://runs/")


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["sqlite", "json"])
async def test_runtime_memory_tool_exposes_verification_provenance_for_semantic_facts(tmp_path, backend):
    from agix_xat.v2.runtime_bridge import RuntimeMemoryFacade

    store = make_memory_store(backend, tmp_path / "shared-workspace.sqlite3")
    manager = MemoryManager(store, namespace="shared-workspace")
    await manager.record_fact(
        record_id="fact-verified", claim_key="reaction-time-effect",
        claim_value="positive", content="The intervention reduced median reaction time.",
        source="experiment-run", confidence=0.97, evidence_refs=["run://r-1"],
    )
    await manager.verify(
        "fact-verified", verifier_id="independent-evaluator",
        method="replay-original-evaluator", evidence_refs=["run://r-1", "replay://r-1"],
    )
    facade = RuntimeMemoryFacade(store, namespace="shared-workspace")
    results = await facade.retrieve(
        "reaction-time-effect", tags=["reaction-time-effect"], limit=3
    )
    assert len(results) == 1
    assert "verification=verified" in results[0].content
    assert "independent-evaluator" in str(results[0].metadata["verification"]["verifier_id"])
    assert results[0].kind == "semantic"

@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["sqlite", "json"])
async def test_successful_procedure_without_independent_replay_gate_stays_unverified(tmp_path, backend):
    manager = MemoryManager(make_memory_store(backend, tmp_path / "promotion-gate.db"), namespace="procedures")
    await manager.record_procedure(
        record_id="procedure-unverified", name="unproven-strategy",
        strategy="A proposed strategy without paired regression evidence.",
        successful=True, evidence_refs=["run://candidate"],
        verifier_id="caller-supplied-verifier", verification_method="caller-claimed-review",
    )
    record = await manager.store.get("procedures", "procedure-unverified")
    assert record.metadata["verification_status"] == "unverified"


@pytest.mark.asyncio
async def test_integrity_backup_recovers_tampered_sqlite_record(tmp_path):
    import sqlite3
    store_path = tmp_path / "integrity.sqlite3"
    manager = MemoryManager(SQLiteMemoryStore(store_path), namespace="integrity")
    await manager.record_episode(
        record_id="episode-safe", task_id="task", objective="original",
        outcome="verified result", evidence_refs=["run://original"],
    )
    # Simulate on-disk corruption outside the store API.
    with sqlite3.connect(store_path) as db:
        db.execute(
            "UPDATE xat_memory SET content=? WHERE namespace=? AND record_id=?",
            ("tampered payload", "integrity", "episode-safe"),
        )
    recovered = await manager.store.get("integrity", "episode-safe")
    assert recovered is not None
    assert "original" in recovered.content
    report = await manager.integrity_check()
    assert report["passed"] is True
    assert report["recovered_records"][0]["record_id"] == "episode-safe"
    # Recovery evidence survives closing and reopening the memory adapter.
    reopened = MemoryManager(SQLiteMemoryStore(store_path), namespace="integrity")
    reopened_report = await reopened.integrity_check()
    assert reopened_report["passed"] is True
    assert reopened_report["recovered_records"][0]["record_id"] == "episode-safe"


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["sqlite", "json"])
async def test_explicit_forgetting_removes_record_and_backup(tmp_path, backend):
    manager = MemoryManager(make_memory_store(backend, tmp_path / "forget.db"), namespace="forget")
    await manager.record_episode(
        record_id="private-episode", task_id="task", objective="sensitive content",
        outcome="old result",
    )
    assert await manager.forget("private-episode", reason="retention request") is True
    assert await manager.store.get("forget", "private-episode") is None
    assert await manager.store.get(
        "__agix_integrity_backup__:forget", "private-episode"
    ) is None
    assert await manager.forget("private-episode") is False


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["sqlite", "json"])
async def test_correct_fact_supersedes_old_claim_with_evidence(tmp_path, backend):
    manager = MemoryManager(make_memory_store(backend, tmp_path / "correct.db"), namespace="corrections")
    await manager.record_fact(
        record_id="fact-old", claim_key="threshold", claim_value="10",
        content="Threshold is 10.", source="initial", confidence=0.8,
    )
    corrected = await manager.correct_fact(
        record_id="fact-old", new_record_id="fact-corrected", new_value="12",
        content="Threshold is 12.", source="verified correction",
        verifier_id="independent-checker", method="replay-and-source-check",
        evidence_refs=["source://primary", "replay://check"],
    )
    old = await manager.store.get("corrections", "fact-old")
    assert corrected.metadata["verification_status"] == "verified"
    assert old.metadata["verification_status"] == "rejected"
    assert old.metadata["verification"]["winning_record_id"] == "fact-corrected"


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["sqlite", "json"])
async def test_consolidation_deduplicates_without_confidence_inflation(tmp_path, backend):
    manager = MemoryManager(make_memory_store(backend, tmp_path / "consolidate.db"), namespace="consolidation")
    for record_id, confidence, ref in [
        ("duplicate-a", 0.9, "source://a"),
        ("duplicate-b", 0.6, "source://b"),
    ]:
        await manager.record_fact(
            record_id=record_id, claim_key="claim", claim_value="same",
            content="Same claim.", source="experiment", confidence=confidence,
            evidence_refs=[ref],
        )
    result = await manager.consolidate()
    assert result["groups_consolidated"] == 1
    merged = await manager.store.get("consolidation", result["record_ids"][0])
    assert merged.confidence == 0.6
    assert merged.metadata["consolidation"]["source_count"] == 2
    assert set(merged.metadata["evidence_refs"]) == {"source://a", "source://b"}


@pytest.mark.asyncio
@pytest.mark.parametrize("backend", ["sqlite", "json"])
async def test_retention_purge_removes_expired_primary_and_backup(tmp_path, backend):
    manager = MemoryManager(make_memory_store(backend, tmp_path / "retention.db"), namespace="retention")
    expired = MemoryRecord(
        record_id="expired-record", namespace="retention", kind=MemoryKind.EPISODIC,
        content="old content", provenance={"source": "test"},
        created_at=datetime.now(timezone.utc) - timedelta(days=2),
        expires_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    await manager.remember(expired)
    assert await manager.store.get("retention", "expired-record") is None
    removed = await manager.purge_expired()
    assert removed >= 2
    assert await manager.store.get("__agix_integrity_backup__:retention", "expired-record") is None


@pytest.mark.asyncio
@pytest.mark.parametrize("corruption", ["modified_backup", "missing_backup"])
async def test_integrity_check_fails_closed_on_bad_or_missing_backup(tmp_path, corruption):
    import sqlite3
    store_path = tmp_path / f"backup-{corruption}.sqlite3"
    manager = MemoryManager(SQLiteMemoryStore(store_path), namespace="backup-check")
    await manager.record_episode(
        record_id="protected-record", task_id="task", objective="protected",
        outcome="verified result",
    )
    backup_namespace = "__agix_integrity_backup__:backup-check"
    with sqlite3.connect(store_path) as db:
        if corruption == "modified_backup":
            db.execute(
                "UPDATE xat_memory SET content=? WHERE namespace=? AND record_id=?",
                ("tampered backup", backup_namespace, "protected-record"),
            )
        else:
            db.execute(
                "DELETE FROM xat_memory WHERE namespace=? AND record_id=?",
                (backup_namespace, "protected-record"),
            )
    report = await manager.integrity_check()
    assert report["passed"] is False
    assert report["errors"]
    assert report["errors"][0]["record_id"] == "protected-record"


@pytest.mark.asyncio
async def test_integrity_recovers_primary_when_checksum_metadata_is_removed(tmp_path):
    import json
    import sqlite3

    store_path = tmp_path / "checksum-stripped-primary.sqlite3"
    manager = MemoryManager(SQLiteMemoryStore(store_path), namespace="checksum-stripped")
    await manager.record_episode(
        record_id="protected", task_id="task", objective="original objective",
        outcome="original outcome",
    )
    with sqlite3.connect(store_path) as db:
        row = db.execute(
            "SELECT metadata_json FROM xat_memory WHERE namespace=? AND record_id=?",
            ("checksum-stripped", "protected"),
        ).fetchone()
        metadata = json.loads(row[0])
        assert "_integrity_sha256" in metadata
        metadata.pop("_integrity_sha256")
        db.execute(
            "UPDATE xat_memory SET content=?, metadata_json=? WHERE namespace=? AND record_id=?",
            ("attacker-modified content", json.dumps(metadata), "checksum-stripped", "protected"),
        )

    recovered = await manager.store.get("checksum-stripped", "protected")
    assert recovered is not None
    assert "original objective" in recovered.content
    assert "attacker-modified" not in recovered.content
    report = await manager.integrity_check()
    assert report["passed"] is True
    assert any(item["record_id"] == "protected" for item in report["recovered_records"])


@pytest.mark.asyncio
async def test_integrity_fails_closed_on_unsealed_record_without_verified_backup(tmp_path):
    from agix_xat.v2.contracts import MemoryKind, MemoryRecord

    backend = SQLiteMemoryStore(tmp_path / "unsealed-no-backup.sqlite3")
    await backend.put(MemoryRecord(
        record_id="legacy-unsealed", namespace="legacy", kind=MemoryKind.EPISODIC,
        content="unsealed content", provenance={"source": "legacy"},
        created_at=datetime.now(timezone.utc),
    ))
    manager = MemoryManager(backend, namespace="legacy")
    with pytest.raises(RuntimeError, match="no verified backup"):
        await manager.store.get("legacy", "legacy-unsealed")


@pytest.mark.asyncio
async def test_partial_conflict_resolution_never_promotes_winner_before_rejecting_rivals(tmp_path):
    manager = MemoryManager(
        SQLiteMemoryStore(tmp_path / "partial-conflict-resolution.sqlite3"),
        namespace="partial-resolution",
    )
    await manager.record_fact(
        record_id="winner", claim_key="critical-threshold", claim_value="12",
        content="The threshold is 12.", source="source-a",
    )
    await manager.record_fact(
        record_id="rival", claim_key="critical-threshold", claim_value="10",
        content="The threshold is 10.", source="source-b",
    )
    original_put = manager.store.put

    async def fail_winner_write(record):
        if record.record_id == "winner":
            raise OSError("simulated interruption before winner promotion")
        return await original_put(record)

    manager.store.put = fail_winner_write
    with pytest.raises(OSError, match="simulated interruption"):
        await manager.resolve_conflict(
            winning_record_id="winner", verifier_id="independent-reviewer",
            method="paired-source-review", evidence_refs=["source://a", "source://b"],
        )

    manager.store.put = original_put
    winner = await manager.store.get("partial-resolution", "winner")
    rival = await manager.store.get("partial-resolution", "rival")
    assert winner.metadata["verification_status"] == VerificationStatus.DISPUTED.value
    assert rival.metadata["verification_status"] == VerificationStatus.REJECTED.value
