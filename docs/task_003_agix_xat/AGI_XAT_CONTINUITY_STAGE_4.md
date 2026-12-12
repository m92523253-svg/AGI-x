# AGI-XAT continuity and recovery — Stage 4

**Work branch:** `research/agix-xat-persistent-autonomy`  
**Status:** Per-attempt checkpointing, integrity validation and durable hypothesis ledger implemented; full crash-injection acceptance remains open.  
**Baseline:** Frozen `0.2.1` tasks and evaluators remain unchanged.

## Recovery contract

A run must be resumable by a new process using the same durable run identifier. Each completed task attempt is checkpointed separately from the final run record. On restart, the runner:
1. Rebuilds the task instance from its frozen task ID and seed.
2. Looks up the checkpoint by run ID, task ID and seed.
3. Verifies task version, evaluator ID and deterministic instance hash.
4. Verifies the checkpoint payload SHA-256 before parsing it.
5. Reuses only a matching completed attempt.
6. Executes only tasks without a valid checkpoint.
7. Records model identities across reused and newly executed attempts, explicitly identifying mixed-model continuation.

A checkpoint mismatch or integrity error fails closed; the runner does not silently apply stale results to a different task version.

## Implementation

The SQLite run store now includes `xat_attempt_checkpoints` with a unique key of `(run_id, task_id, seed)`. The stored attempt JSON is hashed and verified on read. `XATRunner` saves each completed attempt immediately, including partial/failure outcomes, so a process interruption after one completed task does not discard that task's evidence.

The existing job worker already requeues interrupted jobs. It passes the stable job ID to `XATRunner` as the run ID, so requeued work can reuse completed checkpoints. The runner's final run configuration records:
- checkpointed attempts reused,
- attempts newly executed,
- total checkpoint count,
- model identities represented in the final run,
- whether the resumed run contains more than one model identity.

A model change during recovery is therefore permitted but visible. The platform does not pretend that attempts from different models came from one model.

## Current acceptance tests

- New store instance after restart reuses a completed checkpoint.
- A different model executes only the unfinished task.
- The resulting run records both model identities and marks mixed-model continuation.
- Checkpoint payload tampering is detected by SHA-256 verification.
- Frozen task version, evaluator and instance hash must match before reuse.

## Hypothesis continuity

The same durable run database now includes a hypothesis ledger with proposed, active, testing, supported, refuted, inconclusive and blocked states. Every state transition increments an optimistic-concurrency revision and appends an audit event containing the actor, timestamp, prior/new status, rationale and evidence references. Supported/refuted/inconclusive terminal states are rejected unless evidence references are present.

Authenticated API routes allow clients and future research agents to create, list, inspect and update hypotheses:
- `POST /api/xat/research/hypotheses`
- `GET /api/xat/research/hypotheses?workspace=...`
- `GET /api/xat/research/hypotheses/{id}?workspace=...`
- `PATCH /api/xat/research/hypotheses/{id}`
- `GET /api/xat/research/hypotheses/{id}/events?workspace=...`

A hypothesis retains its workspace, confidence, next action, evidence references, related run/task IDs and revision across process restarts and model changes.

## Verification evidence

- Checkpoint, model-switch simulation, job-worker restart and hypothesis-ledger unit tests: [Task 003 run #48952374201](https://github.com/m92523253-svg/AGI-x/actions/runs/48952374201) — successful.
- Pinned runtime integration and independent service/container checks: [run #48952115933](https://github.com/m92523253-svg/AGI-x/actions/runs/48952115933) — successful.
- The unit test simulates an interrupted job by persisting a completed attempt, leaving the job in `running`, starting a new worker, and confirming only the unfinished task is executed by a different model identity. It also verifies checkpoint tamper detection and evidence-gated hypothesis closure.

## Remaining Stage 4 work

- End-to-end job-worker crash injection after a subset of attempts, followed by restart and proof that completed attempts are not rerun.
- A model-switch continuity experiment where model B resumes a partially completed investigation using model A's verified findings and active hypotheses.
- Longer-term research checkpoints for intermediate experiment state, not only completed task attempts.

SQLite checkpoints are single-host durable storage. This does not claim multi-host consensus, replicated storage or survival of loss of the underlying database volume; those require separate backup/replication acceptance tests.
