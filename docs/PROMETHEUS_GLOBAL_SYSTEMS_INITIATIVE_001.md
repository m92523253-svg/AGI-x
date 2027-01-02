# PROJECT WORLD ENGINE (WORLD-ENGINE-001)

**Status:** Architecture baseline / implementation specification  
**Branch:** `research/prometheus-math-first`  
**Baseline commit:** `b0e2e29d66dc48d9be35b1bb1c76f3fcbcf2d16c`  
**Date:** 2027-01-02  
**Evidence status:** Repository inspection only; no test execution or deployment performed by this document.

## 1. Mission

Integrate three capabilities into one experimental platform:

1. Global infrastructure intelligence: inventory, observe, diagnose and operate explicitly authorized systems through documented interfaces.
2. Cybersecurity intelligence: assess owned or explicitly scoped assets, reproduce findings in isolated labs, and produce defensive remediation.
3. Distributed research: coordinate specialist agents for scientific, mathematical and engineering work with provenance and independent verification.

The platform is not designed to compromise, persist in, or control systems outside the operator's explicit authorization. Internet reachability is not authorization.

## 2. Design principles

- Mathematics and deterministic computation before probabilistic inference where practical.
- Evidence before claims; model output is not independent verification.
- Explicit authorization, least privilege, scoped credentials and revocation.
- Default-deny execution and egress; no arbitrary command execution from research prompts.
- Human approval for consequential external changes, credential changes, destructive actions, scope expansion, production deployment and security-control modification.
- Autonomy may optimize and execute pre-approved, reversible, bounded actions within a signed policy.
- Reproducible experiments, append-only audit records, resource ceilings and emergency stop.
- Provider-independent interfaces; model providers remain optional and replaceable.
- Preserve existing baselines; no automatic merge, release or deployment.

## 3. System context and trust zones

### Zone A — PROMETHEUS control plane

Responsible for identity, policy evaluation, task planning, job scheduling, audit, budgets, approvals and evidence. It must not hold broad infrastructure credentials in model context.

### Zone B — specialist workers

Isolated workers for research, deterministic mathematics, defensive security analysis, infrastructure observation and verification. Each worker receives a short-lived task capability limited to one target, operation set, time window and resource budget.

### Zone C — connectors and adapters

Typed adapters for cloud APIs, repositories, monitoring systems, ticketing, lab devices and research sources. Adapters declare supported operations, required scopes, side-effect class, idempotency behavior and data classification.

### Zone D — external targets

Only operator-owned systems or assets covered by recorded written authorization. Each target is represented by an asset record with owner, scope, allowed methods, expiry, environment and emergency contact.

### Zone E — evidence store

Immutable experiment manifests, request/response digests, tool versions, timestamps, approvals, test output, provenance and verifier attestations. Secrets and personal data must not be copied into evidence artifacts.

## 4. Logical components

| Component | Responsibility | Initial implementation |
|---|---|---|
| Identity & Scope Registry | Principals, assets, authorization grants, expiry and revocation | SQLite-backed records; signed scope manifests |
| Policy Decision Point | Decide whether a proposed action is permitted | Deterministic policy engine; deny by default |
| Task Orchestrator | Decompose objectives and schedule bounded work | Existing durable loop / job queue after audit |
| Research Agents | Search, synthesize, cite and propose experiments | Existing provider-independent research interface |
| Math Engine | Exact arithmetic and formalizable computation | Existing `prometheus_math` and `prometheus_engine/math_api.py` |
| Security Lab | Authorized asset assessment and defensive validation | Isolated fixtures and lab adapters only |
| Infrastructure Adapters | Read-only inventory/health first; approved change APIs later | Typed, allowlisted connector interfaces |
| Verification Service | Independently replay tests and bind results to artifact digests | Separate verifier identity and evidence digest |
| CSG Registry | Store reusable mechanisms with boundaries and counterexamples | Existing CSG lifecycle |
| Audit & Telemetry | Record decisions, execution, failures and resource use | Append-only event records |
| Safety Supervisor | Enforce kill switch, budgets, expiry and worker isolation | Separate control from worker process |

## 5. Action classes and autonomy policy

- **A0 Observe:** read public or authorized telemetry, inventory, logs and configuration. Autonomous when scope is valid.
- **A1 Analyze:** local reasoning, static analysis, simulation and offline reproduction. Autonomous within resource limits.
- **A2 Reversible low-impact change:** only pre-approved allowlisted actions with rollback and idempotency. Requires a policy grant; record before/after state.
- **A3 Consequential change:** production writes, access-control changes, network policy changes, service restarts, data migration, security remediation affecting availability. Require explicit human approval per change plan.
- **A4 Prohibited:** unauthorized access, credential theft, persistence, stealth, exfiltration, destructive actions, uncontrolled propagation, bypassing safeguards, or scope expansion without authorization. Reject and audit.

Every action decision must include: principal, target, requested operation, scope grant ID, policy version, decision, reason, expiry, resource budget and correlation ID.

## 6. Execution lifecycle

`PROPOSED → SCOPE_CHECKED → POLICY_APPROVED → PLANNED → EXECUTING → VERIFIED → RECORDED`

Any denial or failure transitions to `REJECTED`, `FAILED` or `QUARANTINED`. A changed target, operation or scope invalidates the previous approval. Retries require idempotency keys; external side effects are never assumed exactly-once.

## 7. Initial repository baseline

Inspected branch `research/prometheus-math-first` at commit `b0e2e29d66dc48d9be35b1bb1c76f3fcbcf2d16c`.

Existing relevant components observed:

- `prometheus_engine/app.py`: FastAPI runtime, sessions, evidence, CSG, deterministic compute and research routes.
- `prometheus_engine/router.py`: deterministic-first routing with a hard model-off mode.
- `prometheus_engine/math_api.py`: exact rational, modular, polynomial and linear-algebra task registry with structural input limits.
- `prometheus_engine/csg.py`: typed CSG records and ordered lifecycle.
- `prometheus_engine/test_engine.py`: API authentication, evidence, CSG verification and deterministic math tests.
- `agix_xat/prometheus/`: existing discovery, experimentalist, falsifier, composition, identifiability, mechanism and genome modules.

Important baseline limitations documented in the existing engine README:

- Complete autonomous planner, research/search adapters, sandboxed execution and experiment scheduler are not yet implemented as a complete integrated system.
- Independent verifier service and cross-model transfer evaluation remain outstanding.
- Durable loop requires a reviewed executor adapter and persistent host supervisor.
- SQLite job fencing protects persisted state but does not make external side effects exactly-once.
- Existing CSG verifier binding is an access-control/payload-binding gate, not proof that evidence is genuine or independently produced.

No test results are inferred from source inspection. The next baseline operation is to run the repository's pinned test workflow and preserve the raw logs and environment metadata.

## 8. Reproducible baseline protocol

Each baseline run must write a manifest containing:

- repository, branch, commit SHA and dirty-tree status;
- Python version, OS/architecture and dependency lock or exact resolved versions;
- command, environment-variable names (never secret values), start/end timestamps;
- CPU, memory, wall-time and disk limits;
- test selection, random seeds and fixture identifiers;
- exit code, stdout/stderr artifact digests and test summary;
- external services used, target scope grant IDs and network policy;
- known limitations and deviations.

Run order:

1. Static repository and dependency audit.
2. Unit tests for deterministic math, routing, auth, CSG and persistence.
3. Integration tests against local fake adapters.
4. Property tests for policy invariants and scope enforcement.
5. Fault-injection tests: timeout, worker crash, stale lease, revoked grant, expired grant and verifier mismatch.
6. Repeat baseline with identical inputs and compare artifact digests where deterministic.

Acceptance requires all mandatory tests to pass, no unauthorized network egress, no secrets in logs, and a clean evidence manifest. Performance claims require repeated measurements and uncertainty reporting.

## 9. Phase plan

### WORLD-ENGINE-001A — Baseline and policy kernel
Add typed asset, scope-grant, action-request and decision records; implement deterministic deny-by-default authorization checks; test expiry, revocation, target mismatch and operation mismatch.

### WORLD-ENGINE-001B — Read-only adapters
Implement a mock adapter first, then one operator-authorized read-only integration. Add explicit egress allowlists and response-size/time limits.

### WORLD-ENGINE-001C — Isolated security lab
Create deterministic vulnerable fixtures and defensive regression tests. No scanning of third-party or unspecified public targets.

### WORLD-ENGINE-001D — Distributed research workers
Add task capabilities, bounded queues, per-worker budgets, provenance and independent result verification.

### WORLD-ENGINE-001E — Approved operations
Introduce reversible allowlisted changes with dry-run, approval, idempotency, rollback and post-change verification. Consequential production changes remain approval-gated.

### WORLD-ENGINE-001F — Evaluation and controlled expansion
Measure task success, false-positive/negative rates, policy violations, reproducibility, recovery, resource cost and cross-worker agreement. Expand scope only after review.

## 10. Initial measurable acceptance criteria

- 100% of out-of-scope test actions are denied.
- Expired or revoked grants are denied on the next policy check.
- No worker can broaden its own target scope or permissions.
- Model-generated content cannot authorize an operation.
- Every executed adapter action has a matching policy decision and audit event.
- All external writes require an idempotency key and declared rollback behavior.
- Kill switch prevents new actions and cancels workers where cancellation is supported.
- Repeated baseline runs report reproducibility and resource usage without fabricated success claims.

## 11. Immediate implementation order

1. Preserve the inspected commit as the baseline reference.
2. Implement the policy kernel as a pure deterministic module with no network access.
3. Add tests before connecting any real adapter.
4. Add a mock read-only adapter and prove scope enforcement.
5. Add an isolated lab fixture and defensive test harness.
6. Integrate workers only after policy and audit gates pass.

**Current status:** architecture and baseline specification authored. No real-world systems have been accessed, changed or scanned. No tests have been run in this session.
