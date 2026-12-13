# AGI-XAT Security Verification Scope

**Status:** internal security regression evidence; **not** a security certification.

This document records the controls exercised by the current AGI-XAT 2.x acceptance suite and the risks that remain outside its demonstrated scope. A passing CI suite is evidence that the tested cases behaved as expected. It is not proof that the platform is secure against all attacks.

## Controls exercised

| Threat area | Implemented control | Verification evidence |
|---|---|---|
| Prompt injection and tool escalation | Strict tool registry; unknown/disallowed tool names are preserved for rejection rather than rewritten into allowed tools; model-provided risk labels cannot grant capabilities. | `xat_tests/test_agix_adversarial.py`; `tests/test_xat_v2_runtime_sanitizer.py` |
| Malformed plans | Strict plan schema, bounded node count, dependency validation, duplicate-ID handling and rejection of malformed planner output. | `tests/test_xat_v2_runtime_sanitizer.py`; `tests/test_xat_v2_runtime.py` |
| Tool/evidence spoofing | Tool failures remain failures; evidence is independently replayed or checked; model assertions do not override evaluator outcomes. | `tests/test_xat_v2_evidence.py`; `xat_tests/test_agix_adversarial.py` |
| Resource exhaustion | Bounded model/tool calls, wall-time limits, token budgets, job queue limits and explicit timeout/failure states. | `tests/test_xat_v2_jobs.py`; `xat_tests/test_agix_adversarial.py` |
| Duplicate commands and restart | Persistent job identity/status, duplicate-command handling and recovery of unfinished work. | `tests/test_xat_v2_jobs.py`; Task 003 workflow |
| Memory namespace leakage | Namespace-scoped retrieval and separate baseline/candidate memory namespaces. | `tests/test_xat_v2_memory_lifecycle.py`; `tests/test_xat_paired_memory_isolation.py` |
| Memory poisoning and contradiction | Conflicting semantic claims remain disputed until evidence-backed resolution; procedural promotion requires verification. | `tests/test_xat_v2_memory_lifecycle.py`; `tests/test_xat_v2_learning.py` |
| Memory tampering | SHA-256 checksums, independent backup namespace, verified restore, durable recovery events, and fail-closed behavior for missing/corrupt backups. | `tests/test_xat_v2_memory_lifecycle.py` |
| Distributed claim races | PostgreSQL transaction-scoped advisory locks, atomic semantic conflict updates/resolution, and backup updates within the transaction. | `tests/test_xat_v2_postgres_memory.py`; PostgreSQL 16 CI service |
| Model identity drift | Workflow verifies the actual local model-weight blob hash and attaches the attestation to each paired raw attempt. | `.github/workflows/xat-v2-comparison.yml`; `scripts/xat_compare_runs.py` |

## Distributed-storage scope

The PostgreSQL integration suite uses independent adapter instances and connection pools against one PostgreSQL service. It verifies shared visibility, concurrent conflicting-claim handling, atomic evidence-backed resolution and integrity-backup consistency.

This is not a physical two-host partition/recovery test. Production behavior under network partitions, failover, split-brain, replication lag and disaster recovery remains unverified. SQLite is a single-host transactional backend; JSON storage is a single-process atomic-replace backend.

## Residual risks and work not certified

The current suite does **not** establish:

- container escape resistance, host-kernel isolation or protection against a compromised runner/host;
- a complete filesystem, network, secret-handling or supply-chain penetration assessment;
- resistance to all prompt-injection variants, model-provider compromise or malicious dependency updates;
- production multi-host partition tolerance, replication correctness or failover recovery;
- an independent third-party penetration test, formal audit, SOC 2/ISO certification or any other external security certification.

The live adversarial workflow is a smoke test. The deterministic unit/integration suite is broader, but neither should be described as comprehensive security certification.

## Release rule

Do not label AGI-XAT security-certified or production-secure based solely on these tests. Any production deployment must separately define its threat model, isolate credentials and execution hosts, configure PostgreSQL/network controls, retain audit evidence, and undergo an independent security review appropriate to its deployment risk.
