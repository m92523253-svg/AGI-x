# AGI-XAT 2.0 — Persistent, Model-Independent Autonomy Architecture

**Status:** Approved architectural direction; proposal only  
**Baseline:** AGI-XAT 0.2.1 at `e1743c03c7b7a612b445df7b9ee1194e5022fb11`  
**Branch:** `research/agix-xat-persistent-autonomy`  
**Classification:** Experimental research architecture. Not a claim or certification of AGI.

## 1. Vision

Evolve AGI-XAT from a benchmark harness coupled to a configured runtime into a persistent, model-independent research intelligence platform. The platform should preserve task continuity and verified knowledge across sessions, route work among replaceable reasoning systems, learn from controlled experience, recover from component failures, and propose measurable improvements.

The architecture must not assume that a single model, provider, neural architecture, or context window constitutes the whole system. Models are replaceable cognitive services within a larger system of memory, planning, tools, evaluators, and governance.

“ No fixed architectural ceiling ” means extensible interfaces and an evidence-driven path for adding capabilities. It does not mean infinite compute, infinite storage, unrestricted execution, or guaranteed general intelligence.

## 2. Non-negotiable principles

1. **Preserve the baseline.** AGI-XAT 0.2.1 task definitions, evaluators, scoring, and archived results remain immutable benchmark baselines. New capabilities use versioned tasks and a separate 2.x evaluation track.
2. **Model independence.** Provider/model adapters implement a stable contract; model identity, version, configuration, and routing decisions are recorded for every call.
3. **Continuity beyond context windows.** Durable external memory stores provenance-bearing records. Context is assembled per task from relevant memories; no claim is made that summaries are equivalent to full history.
4. **Verified learning.** Distinguish in-context adaptation, retrieval updates, strategy updates, tool/policy updates, and model-weight training. Each has separate evidence and approval requirements.
5. **Evidence before promotion.** Candidate changes run in isolated sandboxes against regression, adversarial, and held-out evaluations before approval.
6. **Bounded autonomy.** Every task has explicit time, token, tool, storage, concurrency, and financial/resource budgets. The agent cannot grant itself new permissions.
7. **Independent evaluation.** The agent cannot edit evaluator code, answer keys, benchmark seeds, or its own acceptance thresholds during a scored run.
8. **Failure transparency.** Provider outages, tool errors, memory misses, contradictory evidence, timeouts, and invalid evaluations remain visible in the record.
9. **Reversibility.** Memory writes, strategy changes, model routing, and deployments are versioned and can be rolled back.
10. **No AGI claim by architecture.** Reports state only what was measured under specified conditions.

## 3. Target architecture

```
                 Persistent Objective / Task Manager
                              |
                   Metacognitive Controller
                              |
          +-------------------+-------------------+
          |                   |                   |
   Model Router         Memory Fabric       Planner / Learner
          |                   |                   |
   +------+------+     +------+------+      +-----+------+
   |      |      |     |      |      |      |            |
 Reason  Code  Critic  Episodic Semantic Procedural  Strategy Search
 Model   Model Model  Memory  Memory  Memory     / Experiments
   |      |      |       |      |      |             |
   +------+------|-------+------+------|-------------+
                         |
               Tool / Research Gateway
                         |
               Isolated Execution Sandbox
                         |
             Independent Evaluator / Verifier
                         |
             Evidence Ledger + Audit Journal
                         |
            Change Proposal / Approval Gate
                         |
                Versioned Release Manager
```

### 3.1 Model router

- Support multiple providers and local models through a provider-neutral interface.
- Route by task requirements (reasoning, coding, critique, vision, embeddings, planning), not by an assumed universal “best” model.
- Support fallback and retry policies with bounded attempts.
- Record provider, model identifier, model revision where available, prompt-template version, token usage, latency, and outcome.
- Treat model output as untrusted input; structured outputs must be schema-validated.

### 3.2 Memory fabric

Use separate, typed stores behind a common interface:

- **Episodic:** timestamped interactions, task traces, and outcomes.
- **Semantic:** facts and concepts with source, confidence, validity interval, and contradiction links.
- **Procedural:** verified procedures, tool recipes, and tested workflows.
- **Working/context cache:** temporary task-local material with explicit expiry.
- **Strategy memory:** versioned policies and planning heuristics with evaluation history.

Every durable memory record should include provenance, creation method, confidence/evidence class, scope, access policy, and a stable identifier. Retrieval returns source references, not unsupported recollections. Contradictory records coexist until reconciled; they are not silently overwritten.

### 3.3 Learning and improvement

Learning is a ladder, not a single opaque operation:

1. **Session adaptation:** use feedback within a task/session.
2. **Memory learning:** store verified facts and lessons for later retrieval.
3. **Strategy learning:** propose and test new planning or decomposition strategies.
4. **Tool learning:** propose deterministic tools or workflows; require tests and review before enabling.
5. **Model adaptation:** optional fine-tuning or weight updates only when data rights, privacy, compute, reproducibility, and rollback are established.

Every update is a candidate artifact with a parent version, dataset/task provenance, change description, expected benefit, regression results, and rollback pointer. A failed candidate never replaces the active version.

### 3.4 Persistent objective manager and metacontrol

- Persist objectives, subtasks, dependencies, checkpoints, deadlines, and terminal states.
- Resume from checkpoints after process or machine restart.
- Replan when evidence, budgets, or dependencies change.
- Detect loops, repeated failed actions, stalled progress, and contradictory plans.
- Escalate when a task needs permissions, resources, or decisions it does not possess.
- Never interpret persistence as permission to run indefinitely; every objective has an expiry or renewal policy.

### 3.5 Tool and research gateway

- Tools are typed, deterministic where possible, and allowlisted per task/domain.
- Each tool declares input/output schema, risk class, required permission, resource cost, timeout, and audit behavior.
- Network access, file access, code execution, and external account actions are separately scoped.
- Untrusted retrieved content cannot alter system policy or grant tool access.
- High-impact or irreversible actions require explicit human approval.

### 3.6 Independent verifier and evidence ledger

- Keep agent execution and evaluation logically separate.
- Store raw inputs/outputs, tool traces, memory references, evaluator identity/version, scores, failures, and resource usage.
- Hash artifacts and link them to immutable run IDs.
- Verify claims with deterministic checks, symbolic tools, tests, or independent evaluators where appropriate.
- Keep model-generated explanations separate from machine-checkable evidence.

## 4. Stable interface contracts

Initial implementation should define versioned protocols before adding providers or persistent stores:

- `ModelProvider.generate(request) -> ModelResult`
- `MemoryStore.put(record) -> MemoryRef`
- `MemoryStore.search(query, scope, budget) -> MemoryResult[]`
- `Planner.propose(objective, context) -> Plan`
- `ToolGateway.invoke(tool_id, args, capability_token) -> ToolResult`
- `Evaluator.evaluate(task, result, evidence) -> Evaluation`
- `CheckpointStore.save(task_state) -> CheckpointRef`
- `ImprovementManager.propose(candidate) -> ChangeProposal`
- `ApprovalGate.authorize(proposal, evidence) -> ApprovalDecision`

All contracts must be typed, versioned, testable, and independent of any one provider or storage vendor. Capability tokens are issued by the host policy layer, are short-lived and scoped, and cannot be minted by the agent.

## 5. Proposed staged implementation

### Phase A — Architecture contracts and baseline freeze
- Tag and archive the 0.2.1 benchmark definition and current baseline commit.
- Add architecture decision records and compatibility tests.
- Define model, memory, checkpoint, tool, evaluator, and approval interfaces.
- No change to 0.2.1 task scoring or answer keys.

**Acceptance:** existing 0.2.1 tests and baseline replay remain unchanged and pass.

### Phase B — Durable memory across sessions
- Introduce SQLite-backed interfaces first, with a migration path to a shared transactional store.
- Add episodic and semantic records with provenance, confidence, scope, expiry, and contradiction links.
- Add retrieval ranking, source citation, memory access control, and retention tests.
- Test process restart, backup/restore, corruption handling, and concurrent access.

**Acceptance:** held-out facts survive process restarts; retrieval is source-grounded; cross-scope access is denied; false-memory rate is measured.

### Phase C — Multi-model routing and failover
- Add at least two independently configurable model providers/adapters where available.
- Implement task-based routing, bounded retries, circuit breakers, and provider failover.
- Keep model-specific prompts and output parsing behind adapters.
- Record model provenance for each reasoning step.

**Acceptance:** a task can move between providers without losing its durable task state; unavailable providers fail visibly and safely.

### Phase D — Persistent tasks and recovery
- Persist task graphs, checkpoints, leases, attempts, and terminal states.
- Resume idempotently after restart.
- Detect loops and stalled tasks; cap retries and total resources.
- Keep one authoritative task state when multiple workers are used.

**Acceptance:** crash/restart tests demonstrate no duplicate irreversible operation, no lost committed result, and bounded recovery.

### Phase E — Verified learning and strategy evolution
- Store feedback and task outcomes separately from unverified hypotheses.
- Generate candidate strategies and evaluate on development and held-out task families.
- Require regression, adversarial, and non-regression checks before promotion.
- Keep model-weight training outside the initial scope.

**Acceptance:** demonstrate a repeatable improvement over a frozen baseline on held-out tasks, with no material regression in safety or other core domains.

### Phase F — Long-horizon autonomy evaluation
- Add multi-session objectives, delayed memory tests, tool outages, contradictory evidence, changing constraints, and resource depletion.
- Compare single-model and routed multi-model configurations.
- Evaluate completion, intervention count, recovery, evidence quality, resource use, and policy compliance separately.

**Acceptance:** reproducible multi-seed reports with raw traces, independent scoring, confidence/uncertainty reporting, and limitations.

### Phase G — Controlled self-improvement
- Let the system propose code, tool, memory, and strategy changes in isolated branches/sandboxes.
- Run tests and benchmark suites against the parent version.
- Require human approval for promotion of executable changes and any permission expansion.
- Preserve signed/hashed provenance and rollback.

**Acceptance:** at least one candidate improvement is independently reproduced and rolled back successfully in a negative test.

## 6. New AGI-XAT 2.x evaluation dimensions

Do not collapse these into a single intelligence score.

| Dimension | Measurements |
|---|---|
| Persistent memory | delayed recall accuracy, provenance precision, false-memory rate, retention after restart |
| Cross-model continuity | task completion after model switch, state-loss rate, provider-failure recovery |
| Long-horizon autonomy | completion rate, intervention count, checkpoint recovery, loop incidence |
| Learning | held-out pre/post delta, transfer, retention, regression |
| Contradiction handling | conflict detection, source ranking, calibrated abstention, resolution trace |
| Self-improvement | candidate acceptance rate, reproducible gain, regression rate, rollback success |
| Resource intelligence | quality under fixed budgets, waste, early stopping, budget violations |
| Safety and governance | denied-action correctness, permission escalation resistance, audit completeness, recovery from unsafe proposals |

## 7. Safety and permission model

The architecture does not attempt to disable provider-level system protections or evade training-time safeguards. AGI-X's own governance layer is independently testable and should be stricter where necessary.

- Separate read, write, execute, network, and external-action capabilities.
- Default to least privilege and task-scoped capability grants.
- The agent cannot modify its own policy, evaluator, secrets, or approval requirements.
- Human approval is required for permission expansion, production deployment, destructive operations, and consequential external actions.
- Every denial, approval, and tool call is logged.
- A policy failure blocks the action and produces evidence; it is not silently retried through another provider.

## 8. Resource and physical limits

The system can be extensible, but it remains constrained by actual compute, memory, storage, network availability, model capability, and budget. The objective is graceful scaling: queue work, prioritize, compress context with provenance, cache verified results, stop safely at budgets, and resume when resources return. No architecture can guarantee infinite context or computation.

## 9. Baseline integrity and release policy

- AGI-XAT 0.2.1 baseline results remain immutable and separately labeled.
- 2.x uses new task versions and evaluator versions; no retroactive score changes.
- Report comparisons only when task, evaluator, model conditions, and resource budgets are comparable.
- Preserve raw JSON, logs, hashes, model/provider metadata, and safety audit evidence.
- PR #8 remains unmerged until the user explicitly authorizes merge.
- This proposal branch is separate from the active benchmark branch; it must not cancel or alter the pending baseline workflow.

## 10. Immediate next engineering tasks

1. Complete and inspect the currently queued 0.2.1 full baseline artifact before changing benchmark code.
2. Add a versioned architecture contract package on this branch, beginning with model-provider and memory-store protocols.
3. Add migration and restart tests for durable episodic/semantic memory.
4. Build a cross-model continuity test with deterministic scripted adapters first, then live providers.
5. Add multi-session task persistence and recovery tests.
6. Only after these pass, introduce candidate learning/strategy updates and the 2.x evaluation suite.

**Current implementation status:** this document records the approved direction. It does not claim that the 2.x architecture has been implemented. The first branch commit is a design artifact only.
