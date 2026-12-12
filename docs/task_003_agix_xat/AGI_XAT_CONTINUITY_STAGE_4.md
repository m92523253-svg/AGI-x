# AGI-XAT continuity and recovery — Stage 4

**Work branch:** `research/agix-xat-persistent-autonomy`  
**Status:** Per-attempt checkpointing and integrity validation implemented; unfinished-hypothesis ledger is the next implementation item.  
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

## Remaining Stage 4 work

- Durable hypothesis ledger with proposed/active/testing/supported/refuted/inconclusive/blocked states.
- Append-only hypothesis transition history with actor, timestamp, rationale and evidence references.
- API to list unfinished hypotheses and update their next actions after restart.
- End-to-end job-worker crash injection after a subset of attempts, followed by restart and proof that completed attempts are not rerun.
- A model-switch continuity experiment where model B resumes a partially completed investigation using model A's verified findings and active hypotheses.
- Longer-term research checkpoints for intermediate experiment state, not only completed task attempts.

SQLite checkpoints are single-host durable storage. This does not claim multi-host consensus, replicated storage or survival of loss of the underlying database volume; those require separate backup/replication acceptance tests.
