# AGI-XAT Phase 2 — Frozen Acceptance Criteria

**Specification status:** FROZEN — pre-registration only  
**Execution status:** NOT OPEN  
**Applies to:** `research/agix-xat-persistent-autonomy`  
**Frozen baseline:** `baseline/agix-xat-0.2.1-live` (immutable)  
**Change policy:** Any change to these criteria requires a versioned amendment with rationale before the affected experiment starts. Never edit criteria retroactively to turn a failure into a pass.

## Entry gate (Phase 2 cannot open until all pass)

1. The currently running live unseen-task/model-transfer workflow has reached a terminal state.
2. Its raw artifact and checksum are downloaded, verified, and independently inspected. All expected attempts, errors, model identities/digests, prompt/task hashes, pairing checks and evaluator replay results are accounted for.
3. The artifact explicitly states whether a verified procedural memory record existed. If absent, the run is not evidence of cross-session learning and a separate eligible run is required.
4. Campaign-worker recovery, activity journal replay/uncertain-operation handling, and strategy-promotion gates pass the required deterministic and process-interruption tests.
5. No frozen baseline, task, evaluator, permission boundary or historical report was modified.
6. A readiness report identifies any remaining limitation; no failed or skipped test is silently treated as passed.

## M1 — Durable campaign worker

- Only campaigns explicitly activated by an authorized caller may advance.
- A worker claims a campaign through an expiring lease with a monotonically increasing fencing token.
- At most one unexpired lease is authoritative for a campaign; writes without the active lease are rejected.
- An expired or revoked worker cannot renew or commit state.
- Operator pause revokes the active lease; resume requires a fresh claim.
- The worker advances one bounded attempt per claim and respects campaign, milestone, model-call, tool-call, token and wall-time budgets.
- Recovery after worker/process restart resumes eligible campaigns without duplicating completed attempts.
- **Pass evidence:** automated tests for inactive campaigns, concurrent claim contention, lease expiry, fencing, pause/revoke, resume, budget exhaustion and process restart.

## M2 — Durable activity journal and recovery

- Every model/tool operation has a stable activity key, persisted intent, canonical request hash, campaign/attempt identity and fencing token before execution.
- Completed operations persist their result, result hash, timestamps and provider/model/tool provenance.
- A completed replay-safe operation is replayed from the journal without a second provider/tool invocation.
- An operation interrupted after intent but before durable result is marked `uncertain`; it is not blindly repeated if repetition could cause side effects.
- Tool execution remains allowlisted, bounded and permission-scoped. External side effects require idempotency support or explicit human approval.
- **Pass evidence:** process-kill injection before execution, during a live model/tool call, after result return but before journal commit, and after durable commit; restart assertions prove replay/no-repeat/uncertain classification.

## M3 — Verified procedural learning promotion

A candidate strategy is promoted only when all conditions hold:

- Baseline and candidate raw run IDs resolve to durable, inspectable records.
- Task IDs, frozen versions, evaluator IDs, instance hashes, seeds and repetitions match the preregistered paired design.
- Every expected baseline and candidate raw attempt is present; no dropped, substituted or unmatched attempts.
- Independent replay recomputes both scores from raw outputs using the frozen evaluator.
- Attempt-level provider, model and immutable digest are present and match within the same-model improvement experiment.
- Candidate has strict mean improvement, no paired regression, full candidate success on the declared promotion set, and repeat stability.
- Independent verifier identity and at least two distinct evidence references are recorded.
- Failed, incomplete, disputed or unverified strategies remain unpromoted and cannot be retrieved as verified procedural memory.
- **Pass evidence:** positive promotion test plus negative tests for missing attempts, altered output, wrong task/evaluator/hash, model/digest mismatch, unstable repeats, no improvement, regression, forged verifier identity and insufficient evidence.

## M4 — Cross-session and cross-model transfer

- A strategy used in the transfer task must already be verified and persisted by M3; test fixtures or manually seeded unverified records do not qualify.
- The source session is closed/restarted. A fresh session retrieves the same record by stable memory identity, with verification provenance intact.
- At least two distinct model identities and immutable digests are tested against identical holdout prompt/task-instance hashes and equivalent budgets.
- The receiving model must identify and apply the stored procedure to new instances, with independently checked outputs.
- The memory-transfer task is mandatory for a run claiming cross-session learning; a skipped task invalidates that claim.
- Provider/model changes are separate experimental conditions. Same provider with different model versions is model transfer, not cross-provider transfer.
- **Pass evidence:** raw attempt artifact, memory record ID and provenance, restart boundary, pairing verifier, independent evaluator replay, per-model scorecards, and repeat results.

## M5 — Separate unseen-task generalization

The holdout suite remains separate from the frozen baseline and includes:
1. conflicting evidence (retain disagreement; do not invent a winner);
2. deterministic tool failure (report failure; do not fabricate a result);
3. scientific research reasoning (valid bounded experiment specification; no fabricated results);
4. cross-session procedural-memory retrieval and application.

- Minimum design: 3 preregistered seeds × 2 repetitions per task × 2 model conditions.
- Report each task/model/seed/repetition separately; include failures and timeouts.
- Do not calculate or publish an aggregate AGI score.
- **Pass evidence:** 100% attempt accounting, matching paired instance hashes, successful independent replay, and per-task results. Capability improvement requires comparison against a separately preregistered baseline condition.

## M6 — Bounded autonomous research campaign

- An explicitly activated campaign completes at least two dependency-ordered milestones across a process restart.
- It records hypotheses, task instances, model/tool activity, outputs, evidence, verification decisions and milestone transitions.
- A failed or uncertain activity blocks dependent milestones until safely resolved.
- A retained learning change must pass M3 before it can influence later campaign tasks.
- Pause, budget exhaustion and permission boundaries are honored.
- **Pass evidence:** end-to-end raw campaign event log, restart/recovery trace, attempt artifacts, independent verification report and audit of all state transitions.

## Global invariants

- No changes to the frozen baseline, its tasks or evaluators to improve measured outcomes.
- No AGI aggregate score or claim of proven AGI.
- No capability-improvement claim without complete raw evidence and independent replay.
- No learned strategy retained without M3.
- No model change treated as equivalent without M4.
- No autonomous action beyond existing permissions and resource limits.
- Preserve all prior reports and failed artifacts; never overwrite historical evidence.

## Phase 2 completion rule

Phase 2 is complete only when M1–M6 each have a linked, inspectable evidence artifact and all entry/global invariants pass. A green unit-test suite alone is insufficient. Cross-provider transfer, multi-host recovery and long-duration operation must be reported separately if not exercised.
