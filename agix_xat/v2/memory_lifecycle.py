"""Lifecycle and integrity layer for provider-independent persistent memory.

The underlying MemoryStore owns durability. This layer owns typed memory
semantics, provenance, verification state, explicit relationships and safe
contradiction handling. It never asks an LLM to silently choose which fact wins.
"""
from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Mapping, Sequence

from .contracts import MemoryKind, MemoryQuery, MemoryRecord, MemoryStore
from .integrity import IntegrityMemoryStore


class VerificationStatus(str, Enum):
    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    DISPUTED = "disputed"
    REJECTED = "rejected"


# Capability token used only by the independent raw-attempt promotion module.
# Public memory APIs must never promote a procedural record from caller-supplied claims.
_PROCEDURE_PROMOTION_ISSUER = object()
_PROCEDURE_PROMOTION_VERIFIER = "AGI-XAT-IndependentRawReplayVerifier-v1"


class RelationType(str, Enum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    SUPERSEDES = "supersedes"
    DERIVED_FROM = "derived_from"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)

def _activity_digest(record: MemoryRecord) -> str:
    import hashlib
    import json
    payload = {
        "record_id": record.record_id, "namespace": record.namespace,
        "kind": record.kind.value, "content": record.content,
        "provenance": dict(record.provenance), "metadata": dict(record.metadata),
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def _relations(record: MemoryRecord) -> list[dict[str, str]]:
    raw = record.metadata.get("relations", [])
    if not isinstance(raw, list):
        return []
    return [dict(x) for x in raw if isinstance(x, Mapping)]


def _with_relation(record: MemoryRecord, relation: RelationType, target_id: str) -> MemoryRecord:
    metadata = dict(record.metadata)
    items = _relations(record)
    edge = {"type": relation.value, "target_record_id": target_id}
    if edge not in items:
        items.append(edge)
    metadata["relations"] = items
    return replace(record, metadata=metadata)


class MemoryManager:
    """Typed memory lifecycle over any durable AGI-XAT MemoryStore.

    Namespaces are explicit and independent of model/provider identity. SQLite
    is recommended for single-host concurrent access; the manager serializes
    contradiction updates within this process. Multi-host conflict resolution
    requires a transactional shared store and is intentionally not implied.
    """

    def __init__(self, store: MemoryStore, *, namespace: str, scan_limit: int = 2000):
        if not namespace or not namespace.strip():
            raise ValueError("memory namespace must be non-empty")
        if scan_limit < 1:
            raise ValueError("scan_limit must be positive")
        # All lifecycle-managed writes pass through checksum + verified-backup
        # storage. Wrapping is idempotent to avoid nested integrity layers.
        self.store = store if isinstance(store, IntegrityMemoryStore) else IntegrityMemoryStore(store)
        self.namespace = namespace.strip()
        self.scan_limit = min(int(scan_limit), 10000)
        self._write_lock = asyncio.Lock()

    async def remember(self, record: MemoryRecord) -> str:
        if record.namespace != self.namespace:
            raise ValueError("record namespace does not match this MemoryManager")
        if record.kind == MemoryKind.PROCEDURAL:
            # Public generic writes may add candidate procedures, never verified
            # ones. The private promotion path writes directly after checking
            # its in-process verifier capability.
            metadata = dict(record.metadata)
            metadata["verification_status"] = VerificationStatus.UNVERIFIED.value
            metadata["verification"] = None
            record = replace(record, metadata=metadata)
        if record.kind == MemoryKind.SEMANTIC:
            claim_key = record.metadata.get("claim_key")
            claim_value = record.metadata.get("claim_value")
            if bool(claim_key) != bool(claim_value):
                raise ValueError("semantic claim_key and claim_value must be supplied together")
        async with self._write_lock:
            if record.kind != MemoryKind.SEMANTIC or not record.metadata.get("claim_key"):
                return await self.store.put(record)
            claim_key = str(record.metadata["claim_key"])
            claim_value = str(record.metadata["claim_value"])
            existing = await self.store.search(
                MemoryQuery(self.namespace, "", kinds=[MemoryKind.SEMANTIC], limit=self.scan_limit)
            )
            conflicts = [
                item for item in existing
                if item.record_id != record.record_id
                and item.metadata.get("claim_key") == claim_key
                and str(item.metadata.get("claim_value")) != claim_value
                and item.metadata.get("verification_status", VerificationStatus.UNVERIFIED.value)
                    not in (VerificationStatus.REJECTED.value,)
            ]
            if conflicts:
                now = _utc_now().isoformat()
                new_metadata = dict(record.metadata)
                new_metadata["verification_status"] = VerificationStatus.DISPUTED.value
                new_metadata["disputed_at"] = now
                new_record = replace(record, metadata=new_metadata)
                for old in conflicts:
                    old_metadata = dict(old.metadata)
                    old_metadata["verification_status"] = VerificationStatus.DISPUTED.value
                    old_metadata["disputed_at"] = now
                    old_record = replace(old, metadata=old_metadata)
                    old_record = _with_relation(old_record, RelationType.CONTRADICTS, record.record_id)
                    await self.store.put(old_record)
                    new_record = _with_relation(new_record, RelationType.CONTRADICTS, old.record_id)
                return await self.store.put(new_record)
            return await self.store.put(record)

    async def record_episode(
        self, *, record_id: str, task_id: str, objective: str, outcome: str,
        actions: Sequence[str] = (), source: str = "AGI-XAT runtime",
        model_id: str | None = None, evidence_refs: Sequence[str] = (),
        confidence: float | None = None, metadata: Mapping[str, Any] | None = None,
    ) -> str:
        if not task_id.strip() or not objective.strip() or not outcome.strip():
            raise ValueError("episode task_id, objective and outcome must be non-empty")
        extra = dict(metadata or {})
        extra.update({
            "event_type": "task_episode",
            "task_id": task_id,
            "objective": objective,
            "outcome": outcome,
            "actions": list(actions),
            "evidence_refs": list(evidence_refs),
            "model_id": model_id,
            "verification_status": VerificationStatus.UNVERIFIED.value,
        })
        return await self.remember(MemoryRecord(
            record_id=record_id, namespace=self.namespace, kind=MemoryKind.EPISODIC,
            content=f"Task {task_id}: {objective}\nOutcome: {outcome}",
            provenance={"source": source, "task_id": task_id, "model_id": model_id},
            created_at=_utc_now(), confidence=confidence, metadata=extra,
        ))

    async def record_fact(
        self, *, record_id: str, claim_key: str, claim_value: str, content: str,
        source: str, source_ref: str | None = None, confidence: float = 0.5,
        evidence_refs: Sequence[str] = (), metadata: Mapping[str, Any] | None = None,
    ) -> str:
        if not claim_key.strip() or not claim_value.strip() or not content.strip() or not source.strip():
            raise ValueError("semantic fact claim, content and source must be non-empty")
        extra = dict(metadata or {})
        extra.update({
            "claim_key": claim_key.strip(),
            "claim_value": claim_value.strip(),
            "evidence_refs": list(evidence_refs),
            "verification_status": VerificationStatus.UNVERIFIED.value,
            "relations": list(extra.get("relations", [])),
        })
        provenance = {"source": source}
        if source_ref:
            provenance["source_ref"] = source_ref
        return await self.remember(MemoryRecord(
            record_id=record_id, namespace=self.namespace, kind=MemoryKind.SEMANTIC,
            content=content, provenance=provenance, created_at=_utc_now(),
            confidence=confidence, metadata=extra,
        ))

    async def record_procedure(
        self, *, record_id: str, name: str, strategy: str,
        preconditions: Sequence[str] = (), expected_outcome: str = "",
        successful: bool = False, evidence_refs: Sequence[str] = (),
        verifier_id: str | None = None, verification_method: str | None = None,
        promotion_evidence: Mapping[str, Any] | None = None,
        confidence: float = 0.5, source: str = "AGI-XAT experiment",
    ) -> str:
        """Store a candidate procedure as unverified.

        The verifier-related parameters remain accepted for compatibility, but
        are recorded only as untrusted claims. They cannot promote memory.
        Promotion is reserved for the independent raw-run verifier capability.
        """
        if not name.strip() or not strategy.strip():
            raise ValueError("procedure name and strategy must be non-empty")
        metadata = {
            "procedure_name": name,
            "strategy": strategy,
            "preconditions": list(preconditions),
            "expected_outcome": expected_outcome,
            "successful": bool(successful),
            "evidence_refs": list(evidence_refs),
            "verification_status": VerificationStatus.UNVERIFIED.value,
            "verification": None,
            "untrusted_verification_claim": {
                "verifier_id": verifier_id,
                "method": verification_method,
                "promotion_evidence": dict(promotion_evidence or {}),
            },
        }
        return await self.remember(MemoryRecord(
            record_id=record_id, namespace=self.namespace, kind=MemoryKind.PROCEDURAL,
            content=f"{name}\n{strategy}", provenance={"source": source},
            created_at=_utc_now(), confidence=confidence, metadata=metadata,
        ))

    async def _record_verified_procedure(
        self, *, record_id: str, name: str, strategy: str,
        preconditions: Sequence[str], expected_outcome: str,
        evidence_refs: Sequence[str], verifier_id: str,
        verification_method: str, promotion_evidence: Mapping[str, Any],
        confidence: float = 0.5, source: str = "AGI-XAT independent raw replay",
        extra_metadata: Mapping[str, Any] | None = None,
        _issuer: object | None = None,
    ) -> str:
        if _issuer is not _PROCEDURE_PROMOTION_ISSUER:
            raise PermissionError("procedural memory promotion requires the independent verifier capability")
        gate = dict(promotion_evidence)
        paired_count = int(gate.get("paired_attempt_count", 0) or 0)
        expected_count = int(gate.get("expected_paired_attempt_count", 0) or 0)
        gate_passed = (
            verifier_id == _PROCEDURE_PROMOTION_VERIFIER
            and gate.get("independent_verifier") == _PROCEDURE_PROMOTION_VERIFIER
            and gate.get("regression_passed") is True
            and gate.get("repeat_stable") is True
            and gate.get("independent_verification_passed") is True
            and paired_count > 0 and paired_count == expected_count
            and len(set(evidence_refs)) >= 2
        )
        if not gate_passed:
            raise ValueError("independent procedural promotion evidence is incomplete or invalid")
        verified_at = _utc_now().isoformat()
        metadata = {
            "procedure_name": name,
            "strategy": strategy,
            "preconditions": list(preconditions),
            "expected_outcome": expected_outcome,
            "successful": True,
            "evidence_refs": list(evidence_refs),
            "verification_status": VerificationStatus.VERIFIED.value,
            "verification": {
                "verifier_id": verifier_id,
                "method": verification_method,
                "verified_at": verified_at,
                "evidence_refs": list(evidence_refs),
                "promotion_gate": gate,
            },
        }
        allowed_extra_keys = {
            "domain", "transfer_scope", "source_task_id", "task_id",
            "task_version", "evaluator_id", "turn_strategy",
        }
        for key, value in dict(extra_metadata or {}).items():
            if key in allowed_extra_keys:
                metadata[key] = value
        return await self.store.put(MemoryRecord(
            record_id=record_id, namespace=self.namespace, kind=MemoryKind.PROCEDURAL,
            content=f"{name}\n{strategy}", provenance={"source": source},
            created_at=_utc_now(), confidence=confidence, metadata=metadata,
        ))

    async def verify(
        self, record_id: str, *, verifier_id: str, method: str,
        evidence_refs: Sequence[str], confidence: float | None = None,
    ) -> MemoryRecord:
        if not verifier_id.strip() or not method.strip() or not evidence_refs:
            raise ValueError("verification requires verifier_id, method and evidence_refs")
        record = await self.store.get(self.namespace, record_id)
        if record is None:
            raise KeyError(record_id)
        if record.kind == MemoryKind.PROCEDURAL:
            raise PermissionError(
                "procedural memory can only be verified by independent raw-attempt promotion"
            )
        if record.metadata.get("verification_status") == VerificationStatus.DISPUTED.value:
            raise ValueError("disputed memory must be resolved explicitly before verification")
        metadata = dict(record.metadata)
        metadata["verification_status"] = VerificationStatus.VERIFIED.value
        metadata["verification"] = {
            "verifier_id": verifier_id,
            "method": method,
            "verified_at": _utc_now().isoformat(),
            "evidence_refs": list(evidence_refs),
        }
        metadata["evidence_refs"] = list(dict.fromkeys(
            list(metadata.get("evidence_refs", [])) + list(evidence_refs)
        ))
        updated = replace(
            record, metadata=metadata,
            confidence=record.confidence if confidence is None else confidence,
        )
        await self.store.put(updated)
        return updated

    async def resolve_conflict(
        self, *, winning_record_id: str, verifier_id: str, method: str,
        evidence_refs: Sequence[str],
    ) -> list[MemoryRecord]:
        if not verifier_id.strip() or not method.strip() or not evidence_refs:
            raise ValueError("conflict resolution requires verifier_id, method and evidence_refs")
        async with self._write_lock:
            winner = await self.store.get(self.namespace, winning_record_id)
            if winner is None or winner.kind != MemoryKind.SEMANTIC:
                raise KeyError(winning_record_id)
            claim_key = winner.metadata.get("claim_key")
            if not claim_key:
                raise ValueError("winning record has no claim_key")
            candidates = await self.store.search(
                MemoryQuery(self.namespace, "", kinds=[MemoryKind.SEMANTIC], limit=self.scan_limit)
            )
            related = [x for x in candidates if x.metadata.get("claim_key") == claim_key]
            # Local backends may need several durable writes. Reject every
            # losing claim before promoting the winner, so an interruption can
            # leave the claim disputed but can never expose a partially resolved
            # winner as verified while conflicting records remain unresolved.
            related.sort(key=lambda item: item.record_id == winning_record_id)
            # PostgreSQL can resolve every claim version under one shared
            # transaction/advisory lock; local backends use the same safe API
            # through the existing serialized per-record fallback below.
            atomic_resolver = getattr(self.store, "resolve_semantic_claim", None)
            if atomic_resolver is not None:
                atomic_result = await atomic_resolver(
                    namespace=self.namespace, claim_key=str(claim_key),
                    winning_record_id=winning_record_id, verifier_id=verifier_id,
                    method=method, evidence_refs=evidence_refs,
                )
                if atomic_result is not None:
                    return list(atomic_result)
            now = _utc_now().isoformat()
            changed = []
            for item in related:
                metadata = dict(item.metadata)
                is_winner = item.record_id == winning_record_id
                metadata["verification_status"] = (
                    VerificationStatus.VERIFIED.value if is_winner
                    else VerificationStatus.REJECTED.value
                )
                metadata["verification"] = {
                    "verifier_id": verifier_id,
                    "method": method,
                    "verified_at": now,
                    "evidence_refs": list(evidence_refs),
                    "resolution": "selected" if is_winner else "rejected_conflicting_claim",
                    "winning_record_id": winning_record_id,
                }
                metadata["evidence_refs"] = list(dict.fromkeys(
                    list(metadata.get("evidence_refs", [])) + list(evidence_refs)
                ))
                updated = replace(item, metadata=metadata)
                if not is_winner:
                    updated = _with_relation(updated, RelationType.SUPERSEDES, winning_record_id)
                await self.store.put(updated)
                changed.append(updated)
            return changed

    async def retrieve(
        self, text: str = "", *, kinds: Sequence[MemoryKind] = (),
        limit: int = 10, min_confidence: float | None = None,
        verification: VerificationStatus | None = None,
    ) -> list[MemoryRecord]:
        records = await self.store.search(MemoryQuery(
            self.namespace, text, kinds=kinds, limit=limit,
            min_confidence=min_confidence,
        ))
        if verification is not None:
            records = [
                item for item in records
                if item.metadata.get("verification_status", VerificationStatus.UNVERIFIED.value)
                    == verification.value
            ]
        return list(records)

    async def retrieve_verified_facts(
        self, text: str = "", *, limit: int = 10, min_confidence: float = 0.0,
    ) -> list[MemoryRecord]:
        return await self.retrieve(
            text, kinds=[MemoryKind.SEMANTIC], limit=limit,
            min_confidence=min_confidence, verification=VerificationStatus.VERIFIED,
        )

    async def correct_fact(
        self, *, record_id: str, new_record_id: str, new_value: str,
        content: str, source: str, verifier_id: str, method: str,
        evidence_refs: Sequence[str], confidence: float = 0.5,
    ) -> MemoryRecord:
        """Correct a semantic claim while retaining an auditable supersession trail."""
        previous = await self.store.get(self.namespace, record_id)
        if previous is None or previous.kind != MemoryKind.SEMANTIC:
            raise KeyError(record_id)
        claim_key = previous.metadata.get("claim_key")
        if not claim_key:
            raise ValueError("corrected semantic record has no claim_key")
        if str(previous.metadata.get("claim_value")) == str(new_value):
            raise ValueError("correction must change the existing claim value")
        if not verifier_id.strip() or not method.strip() or not evidence_refs:
            raise ValueError("correction requires independent verifier, method and evidence")
        await self.record_fact(
            record_id=new_record_id, claim_key=str(claim_key), claim_value=new_value,
            content=content, source=source, confidence=confidence,
            evidence_refs=evidence_refs,
            metadata={"correction_of": record_id},
        )
        await self.resolve_conflict(
            winning_record_id=new_record_id, verifier_id=verifier_id,
            method=method, evidence_refs=evidence_refs,
        )
        corrected = await self.store.get(self.namespace, new_record_id)
        if corrected is None:
            raise RuntimeError("corrected memory disappeared after conflict resolution")
        return corrected

    async def forget(self, record_id: str, *, reason: str = "explicit user request") -> bool:
        """Delete a record and its recovery backup; retain only a content-free audit tombstone."""
        record = await self.store.get(self.namespace, record_id)
        if record is None:
            return False
        digest = _activity_digest(record)
        deleted = await self.store.delete(self.namespace, record_id)
        if deleted:
            audit_namespace = f"__agix_memory_audit__:{self.namespace}"
            audit = MemoryRecord(
                record_id=f"forget:{record_id}:{_utc_now().strftime('%Y%m%dT%H%M%S%fZ')}",
                namespace=audit_namespace, kind=MemoryKind.WORKING,
                content="A memory record was explicitly forgotten.",
                provenance={"source": "AGI-XAT memory lifecycle"},
                created_at=_utc_now(), confidence=1.0,
                metadata={"forgotten_record_sha256": digest, "reason": reason[:240]},
            )
            await self.store.put(audit)
        return bool(deleted)

    async def consolidate(self) -> dict:
        """Consolidate duplicate verified semantic claims without confidence inflation."""
        records = await self.store.search(
            MemoryQuery(self.namespace, "", kinds=[MemoryKind.SEMANTIC], limit=self.scan_limit)
        )
        groups: dict[tuple[str, str], list[MemoryRecord]] = {}
        all_values: dict[str, set[str]] = {}
        for item in records:
            key = item.metadata.get("claim_key")
            value = item.metadata.get("claim_value")
            if not key or not value or item.record_id.startswith("consolidated:"):
                continue
            groups.setdefault((str(key), str(value)), []).append(item)
            all_values.setdefault(str(key), set()).add(str(value))
        consolidated = []
        skipped_conflicts = 0
        for (claim_key, claim_value), items in groups.items():
            if len(items) < 2:
                continue
            if len(all_values.get(claim_key, set())) > 1 or any(
                item.metadata.get("verification_status") == VerificationStatus.DISPUTED.value
                for item in items
            ):
                skipped_conflicts += 1
                continue
            source_ids = sorted({item.record_id for item in items})
            evidence_refs = sorted({
                str(ref) for item in items
                for ref in item.metadata.get("evidence_refs", [])
            })
            # Conservative aggregation: consolidation never raises confidence.
            confidences = [item.confidence for item in items if item.confidence is not None]
            confidence = min(confidences) if confidences else None
            import hashlib
            stable = hashlib.sha256(
                (self.namespace + "\\0" + claim_key + "\\0" + claim_value).encode("utf-8")
            ).hexdigest()[:24]
            metadata = {
                "claim_key": claim_key,
                "claim_value": claim_value,
                "evidence_refs": evidence_refs,
                "verification_status": VerificationStatus.UNVERIFIED.value,
                "relations": [
                    {"type": RelationType.DERIVED_FROM.value, "target_record_id": rid}
                    for rid in source_ids
                ],
                "consolidation": {
                    "source_record_ids": source_ids,
                    "source_count": len(source_ids),
                    "confidence_policy": "minimum_source_confidence_no_inflation",
                },
            }
            record = MemoryRecord(
                record_id=f"consolidated:{stable}", namespace=self.namespace,
                kind=MemoryKind.SEMANTIC,
                content=f"Consolidated claim {claim_key}: {claim_value}",
                provenance={"source": "AGI-XAT autonomous memory consolidation",
                            "source_record_ids": source_ids},
                created_at=_utc_now(), confidence=confidence, metadata=metadata,
            )
            await self.remember(record)
            consolidated.append(record.record_id)
        return {
            "namespace": self.namespace,
            "groups_consolidated": len(consolidated),
            "record_ids": consolidated,
            "conflicting_groups_skipped": skipped_conflicts,
            "confidence_inflation": False,
        }

    async def purge_expired(self) -> int:
        purge = getattr(self.store, "purge_expired", None)
        if purge is None:
            raise NotImplementedError("memory backend does not support retention purging")
        return int(await purge(self.namespace))

    async def integrity_check(self) -> dict:
        check = getattr(self.store, "integrity_check", None)
        if check is None:
            return {
                "namespace": self.namespace, "passed": False,
                "error": "memory backend does not expose integrity verification",
            }
        return await check(self.namespace, limit=self.scan_limit)

