# AGI-XAT persistent memory foundation — Stage 2

**Work branch:** `research/agix-xat-persistent-autonomy`  
**Baseline:** `baseline/agix-xat-0.2.1-live` (unchanged)  
**Status:** Core memory lifecycle and runtime persistence integrated; acceptance tests running/passing in parts. This is not yet the AGI-XAT 3.0 release.

## Design objective

Memory is a platform service, not a model feature. Its namespace and durable records are independent of the selected LLM/provider. Replacing a model must not erase task history, verified facts, or successful procedures.

The current implementation builds on the provider-neutral `MemoryStore` protocol and the existing SQLite and atomic JSON stores. The new lifecycle layer adds typed semantics without changing the frozen task catalog or its evaluators.

## Memory types

| Type | Purpose | Current write path |
|---|---|---|
| Episodic | What happened in a prior task/run | `XATRunner` automatically records evaluated attempts |
| Semantic | Claims, facts and relationships | `MemoryManager.record_fact` |
| Procedural | Strategies/workflows and their outcomes | `MemoryManager.record_procedure` |
| Working | Short-lived task context | Existing runtime working memory |

Each record retains a namespace, content, source provenance, timestamp, optional confidence, evidence references, and structured metadata. Episode records also retain task ID/version, evaluator ID, seed, score/status, actions observed in the safety audit, run reference, and model identity when available.

## Verification and contradiction policy

Semantic facts begin as `unverified`. A fact becomes `verified` only through an explicit verification call containing a verifier identity, method, timestamp and evidence references. A procedural record can be marked verified only when the caller supplies a successful outcome, evidence references, verifier identity and method.

When two semantic records share a `claim_key` but assert different `claim_value` values:
1. Both records are preserved.
2. Both are marked `disputed`.
3. Bidirectional `contradicts` relationships are added.
4. Verified retrieval excludes disputed facts.
5. A separate, evidence-bearing `resolve_conflict` operation is required to select a winner. The selected claim becomes verified; conflicting claims are marked rejected and linked with a `supersedes` relationship.

The system does not silently overwrite an older claim or ask the generating model to adjudicate its own contradiction.

## Runtime integration

- `MemoryManager` is backend-independent and accepts the existing `MemoryStore` protocol.
- The API composition path creates a durable SQLite memory store and a stable workspace namespace when persistent memory is enabled.
- The runtime's memory facade shares the configured namespace when workspace scope is selected. Session scope remains available for isolated tasks.
- `XATRunner` writes one episodic record per evaluated attempt after the run. Persistence errors are captured in run configuration and do not rewrite evaluator outcomes.
- Runtime retrieval matches explicit tags, semantic claim keys, procedure names and task identifiers. Semantic/procedural results are returned with verification status, confidence, source and evidence references visible to the model.
- The CLI and asynchronous job worker both pass the configured memory manager to the runner.
- Memory initializes independently of model configuration, so the durable workspace can exist and be inspected even when no inference provider is connected.
- Authenticated service endpoints expose `GET /api/xat/memory/search`, `POST /api/xat/memory/facts`, `POST /api/xat/memory/facts/{record_id}/verify`, `POST /api/xat/memory/conflicts/resolve`, and `POST /api/xat/memory/procedures`. The runtime status endpoint reports whether persistent memory is configured and its namespace.

Default configuration for a single-owner service:
- `AGIX_XAT_PERSISTENT_MEMORY_ENABLED=true`
- `AGIX_XAT_MEMORY_DB_PATH=./data/agix_xat_memory.sqlite3`
- `AGIX_XAT_MEMORY_NAMESPACE=agix-xat`
- `AGIX_XAT_MEMORY_SCOPE=shared` (stable workspace namespace)

Use a distinct memory namespace or separate service/database per tenant. A shared namespace is a workspace boundary, not a substitute for multi-tenant authorization. Set `AGIX_XAT_MEMORY_SCOPE=session` when a task must not retrieve records from other sessions; the runner's episodic workspace remains separately namespaced.

## Verification evidence

- Lifecycle and API unit tests: [Task 003 run #48951478808](https://github.com/m92523253-svg/AGI-x/actions/runs/48951478808) — successful.
- Pinned real-runtime integration, Compose validation, container build and standalone health check: [run #48951400582](https://github.com/m92523253-svg/AGI-x/actions/runs/48951400582) — successful.
- Controlled cross-session experiment: [run #48951177911](https://github.com/m92523253-svg/AGI-x/actions/runs/48951177911), [artifact #16607505084](https://github.com/m92523253-svg/AGI-x/actions/runs/48951177911/artifacts/16607505084), ZIP SHA-256 `fff0b25ceeed56615b06e9a78ebbbb4968f278e7809fc92079fe16d8d506ed8a`.
  - Shared-scope positive control: passed using separate adapter instances and a reopened SQLite store; one record was retrieved.
  - Session-isolation negative control: passed; the reader namespace returned no record.
  - Provider was deterministic; this validates runtime/store wiring, not live-model memory quality.

## Current tests

The lifecycle suite covers:
- Process restart using a newly constructed store/manager.
- Episodic, semantic and procedural records.
- Explicit verification and confidence filtering.
- Contradictory claims retained as disputed and explicitly resolved.
- Namespace isolation.
- Runner-to-episode persistence with task/evaluator provenance and model identity.
- Runtime-facing retrieval of semantic verification metadata.

The real-runtime integration workflow also exercises the pinned AGI-X runtime, durable SQLite memory facade, cross-session positive/negative controls, Compose configuration, container build and standalone health check.

## Acceptance boundaries still open

This foundation is not yet a claim of complete persistent intelligence. Remaining work includes:
- A production memory inspection/curation API and stronger workspace/tenant authorization.
- Embedding/vector retrieval and hybrid ranking for large knowledge bases; current lookup is bounded deterministic text/key retrieval.
- Transactional multi-process/multi-host contradiction resolution and replication.
- Memory compaction, archival, retention policies and backup/restore verification.
- A full live-model restart-and-switch experiment where a different model retrieves and applies a previously verified finding without re-supplying the original prompt.
- Independent evaluation of whether retrieved knowledge is correctly applied, not merely retrieved.

These gaps are carried forward into the Stage 2 acceptance plan. The memory layer is a durable foundation; it is not yet evidence that AGI-XAT has learned a general skill or achieved AGI.
