# AGI-XAT persistent intelligence engineering blueprint

**Status:** Design and implementation plan; not a claim that persistent autonomous intelligence is complete.  
**Branch:** `research/agix-xat-persistent-autonomy`  
**Baseline:** `baseline/agix-xat-0.2.1-live` remains frozen.

## Objective

Build a system that accumulates verified knowledge, resumes bounded research after interruption, learns from measured failures, and preserves useful cognition across model/provider changes. Intelligence claims remain tied to frozen evaluators, raw attempts, provenance and independent replay.

## Architecture decisions

### 1. Separate execution history, checkpoints and long-term memory

Use three distinct durable layers:

- **Event history:** append-only record of campaign transitions, activity intents, activity results, retries, approvals, failures and model identity.
- **Execution checkpoint:** current campaign/milestone/task position, pending dependencies, resource counters and lease/fencing generation.
- **Long-term memory:** episodic observations, semantic facts and procedural strategies with source provenance, scope, confidence, verification status and contradiction state.

A checkpoint is not a substitute for history; a memory fact is not a command. Retrieved memory is untrusted evidence until independently verified.

### 2. Durable activity protocol

Treat every external side effect or nondeterministic operation (LLM call, web retrieval, tool execution, file access) as an activity with:

1. a stable idempotency key derived from campaign, milestone, task instance, repetition and activity index;
2. a persisted intent event before execution;
3. bounded timeout, model/tool/token limits and allowlisted permissions;
4. a persisted result, response hash, provider/model/digest, usage and timestamps;
5. a checkpoint update only after the result is durably recorded.

Recovery must replay recorded activity results rather than call a model or tool again for an already-completed activity. If a worker dies after a remote call but before recording the result, the activity is explicitly marked uncertain and requires reconciliation; do not silently assume exactly-once execution.

### 3. Durable campaign worker

Add a worker around the existing one-attempt `ResearchCoordinator.advance` operation:

- claim eligible campaigns atomically using a SQLite transaction;
- use expiring leases, heartbeats and monotonically increasing fencing tokens;
- let another worker recover expired leases without accepting stale writes from the former worker;
- advance one bounded attempt per claim;
- persist the attempt and event before releasing the lease;
- pause on exhausted budgets, unresolved activity outcomes, failed acceptance gates or required human approval;
- support graceful shutdown and startup recovery.

Initial implementation remains single-host SQLite/WAL. Multi-host operation requires a shared transactional database and explicit coordination tests; a shared SQLite file is not presented as distributed consensus.

### 4. Evidence-gated autonomous learning

Keep the existing `FailureDiagnoser`, `StrategyProposer`, `StrategySandboxAdapter` and paired evaluator gate. Strengthen them with:

- diagnoses tied to exact attempt IDs, task fingerprints and structured evaluator findings;
- strategy patches limited to prompt/strategy overlays;
- baseline and candidate replay from isolated copies of the same memory snapshot;
- frozen tasks/evaluators and identical per-attempt budgets;
- full paired raw-attempt coverage and repeat stability;
- cross-seed and cross-task transfer checks before generalizing a procedure;
- independent verifier replay before promotion to verified procedural memory;
- human approval for broad promotion or any permission/tool-scope change.

Failed or inconclusive strategies remain unverified and cannot be silently reused as successful procedures.

### 5. Model-independent cognition

Keep planning, memory, verification, learning, metacognition and campaign orchestration behind provider-neutral contracts. Record provider, model ID, immutable model digest (when exposed), adapter version, runtime version and inference settings on every attempt, including failures and timeouts.

A model replacement is a new experimental condition, not an equivalent substitute. Validate it using:
- the same frozen task/evaluator pairs;
- the same verified memory snapshot;
- new unseen instances and seeds;
- a separate provider/model identity;
- transfer and regression scorecards;
- raw traces and resource/safety audits.

### 6. Independent verification

Separate the proposer, executor and verifier roles. The verifier must not accept a model's self-reported success. It consumes raw output, tool results, task fingerprint, evaluator evidence and provenance. For scientific claims, add domain-specific checks (schema, dimensional consistency, reproducibility, source validation and, where applicable, symbolic/formal checks).

## Delivery stages and acceptance gates

| Stage | Deliverable | Required evidence |
|---|---|---|
| A | Phase 1 output/planner fixes | Runtime integration tests and frozen 24-attempt raw artifact |
| B | Durable campaign leases and worker | Concurrent claim tests, lease expiry, stale-worker fencing, restart and graceful-shutdown tests |
| C | Activity intent/result journal | Kill injection before/after each activity boundary; no duplicate completed calls on replay |
| D | Live autonomous learning | Live proposer, isolated paired replay, original evaluator gate, full artifact |
| E | Model-switch transfer | Same memory snapshot, two live providers/models, unseen tasks, model digests and paired scorecards |
| F | Long-duration campaign | Multi-milestone live run, interruption/recovery, budget exhaustion and audit trail |
| G | Broader generalization | New tasks, seeds, conflicting evidence, tool outages and independent verification |

## Non-negotiable invariants

- Frozen baseline, task definitions and evaluators are not modified to create passes.
- No capability claim without raw attempt evidence.
- No procedure is promoted without independent verification and regression tests.
- No model switch is treated as equivalent without a measured transfer experiment.
- No worker can exceed existing per-attempt or campaign resource ceilings.
- No autonomous expansion of tools, permissions, network access or write authority.
- No aggregate AGI score or certification is produced.

## External engineering patterns reviewed

These are design references, not dependencies or proof of AGI-XAT capability:

- [Temporal durable execution](https://docs.temporal.io/durable-execution) — event history, replay, recorded activity results and worker recovery.
- [Temporal workflows](https://docs.temporal.io/workflows) — deterministic replay constraints and treating external I/O as activities.
- [LangGraph persistence](https://langchain-ai.github.io/langgraph/concepts/persistence/) — separation of thread checkpoints from cross-thread long-term stores.
- [LangGraph checkpointing](https://langchain-ai.github.io/langgraph/reference/checkpoints/) — checkpoint identity, pending writes and persistence backends.
- [OpenHands persistent memory](https://github.com/OpenHands/docs/blob/main/sdk/guides/persistent-memory.mdx) — scoped, curated memory indexes and explicit treatment of retrieved memory as untrusted content.

## Current implementation boundary — updated 2026-12-12

### Implemented on the feature branch

- Explicit campaign activation; draft campaigns do not execute until activated by an operator.
- A bounded service-lifecycle campaign worker that advances one campaign attempt per claim.
- SQLite single-host leases with monotonically increasing fencing tokens; campaign state writes made by a worker require its current lease.
- Append-only campaign activity records with stable operation keys, intent hashes, result hashes and replayable model/tool outputs.
- Completed sub-operations are replayed only when the new operation intent exactly matches the recorded intent. Interrupted or failed sub-operations with ambiguous outcomes block and pause the campaign for reconciliation.
- A separate raw-run verifier reconstructs frozen task instances, checks attempt fingerprints, loads baseline/candidate run records and replays the original evaluators before procedural memory can be promoted.
- A separate unseen-task harness for conflicting evidence, tool failure, research experiment design and cross-session use of verified procedures.
- A model-transfer comparison harness for 2–4 adapters, plus holdout evaluator replay and same-instance/prompt-hash checks.
- Model digest, prompt hash, output and evaluator provenance are retained where the provider exposes them.

### Verified engineering tests

- Task 003 workflow [#48966871813](https://github.com/m92523253-svg/AGI-x/actions/runs/48966871813) passed on commit `9374127a0399cfe280f2c5905f0c873af7d577fb`: seven unittest checks and 69 pytest checks. The expanded test discovery includes campaign lease/fencing, activity journal replay, independent strategy promotion and holdout transfer tests.
- Runtime integration workflow [#48966826478](https://github.com/m92523253-svg/AGI-x/actions/runs/48966826478) passed, including the independent runtime container build.
- Live unseen-task/model-transfer workflow [#48966983992](https://github.com/m92523253-svg/AGI-x/actions/runs/48966983992) has been triggered. Its raw artifact has not yet been inspected; no live transfer claim is made.
- The live workflow compares two Ollama model versions and conditionally adds OpenAI only if the Actions secret is configured. It explicitly permits omission of the cross-session memory task when no verified procedure exists; such a run cannot be described as testing memory transfer.

### Still not demonstrated

- The worker is single-host and SQLite-backed. It is not a distributed multi-host scheduler or consensus system.
- No live, multi-hour campaign has yet demonstrated unattended operation through repeated real process kills.
- Activity replay is implemented for the instrumented runtime model/tool calls, but true crash injection at every external-I/O boundary and provider-specific reconciliation remain to be tested.
- The new holdout harness has deterministic test-adapter coverage; it has not yet completed a live run across two independently configured model providers.
- Model equivalence, unseen-task generalization and cross-session transfer remain unproven until live raw artifacts are produced and independently inspected.
- Campaign execution remains explicitly activated and bounded by the existing per-attempt and campaign limits. Uncertain operations pause for operator review; no automatic permission expansion is permitted.

These are engineering deliverables and test results, not evidence that AGI-XAT is proven AGI or that persistent intelligence is complete.
