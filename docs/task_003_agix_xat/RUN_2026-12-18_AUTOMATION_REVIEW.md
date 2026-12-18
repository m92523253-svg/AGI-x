# AGI-XAT 2.0 — Automation research run (2026-12-18)

## Scope and repository inspection

- Repository: `m92523253-svg/AGI-x`
- Active experimental branch: `research/agix-xat-generalization-v1.2`
- Frozen baseline branch: `baseline/agix-xat-0.2.1-live` (read-only; no writes made)
- PR #9: open, draft, unmerged; head `research/agix-xat-2.0-stage3` at `5f4ecca6d8dda688847d062720028f77970f75f7`.
- PR #19: merged into the Stage 3 development branch; no further merge action taken.
- A branch comparison against the frozen baseline reports the branches have diverged (experimental branch 754 commits ahead, 2 behind at inspection). This is a repository-history comparison, not evidence that the baseline was modified by this run.
- The separate path `.github/workflows/xat-live-polynomial-generalization.yml` does not exist on the active branch. The live polynomial job is defined inside `.github/workflows/task-003-agix-xat.yml`.

## Workflow evidence inspected

### Run 49473224540 — deterministic Task 003 job

GitHub Actions job `152298841830` completed successfully. The corrected holdout-isolation assertion is included in this successful run. The prior substring-collision test-development failure remains historical and was not reclassified as a product defect.

### Run 49473224566 — live polynomial job

GitHub Actions job `152298659030` failed during its deterministic benchmark test-collection step, before runtime extraction, Ollama startup, model pull, or model execution. The log shows repeated collection errors caused by:

```
ModuleNotFoundError: No module named 'agix'
```

The runtime installation and all six model attempts were skipped. Artifact enumeration returned no artifacts. This is an environment/provisioning failure, not a model reasoning failure; no polynomial score may be inferred from this run.

The currently fetched Task 003 workflow has since been revised: it installs the pinned runtime before test collection in the main test job, and its live job also installs the pinned runtime before Ollama/model execution. That is a plausible correction to the ordering defect, but no fresh run was dispatched or verified during this session. Therefore the live workflow remains unaccepted.

## Source audit findings

- `__init__.py` now treats the separately distributed `agix` runtime as optional, catching only `ModuleNotFoundError` whose missing module name is exactly `agix`; unrelated missing imports are re-raised.
- The polynomial task and independent verifier are version 1.2.1 in the active branch. The verifier reconstructs tasks from seeds and recomputes scores from raw outputs, with separate validation paths for recorded runtime failures and answer-bearing attempts.
- The runner captures the task hash, prompt, raw attempt, evaluator identity, model identity and digest, seed, and artifact checksum. Its process exit code currently gates identity/pairing validity, not strict model success. This is acceptable for retaining a valid negative baseline, but reports must keep experiment outcome separate from artifact/identity validity.
- The task's expected coefficients and hidden holdout values appear in evaluator evidence after evaluation. They are not included in the model prompt; keep artifacts sealed from the model until execution has ended.
- No new paired learning experiment was authorized by the evidence: there is still no verified v1.2.1 procedure to test as learned experience.

## Codex and Stage 0/5 review status

PR #9 remains draft and unmerged. The latest visible PR #9 discussion includes the user's explicit `@codex` request to address prompt-hash integrity and transactional worker lease fencing. No Codex implementation response or resulting fix commit was visible in the fetched PR #9 discussion during this run.

Outstanding independently documented blockers:
1. Transfer replay must compare recomputed prompt SHA-256 with both the frozen expected prompt and the recorded `attempt.prompt_sha256`, with a stored-hash-only tampering test.
2. Worker claim/checkpoint/retry/completion/recovery writes need transactional lease-token or fencing-generation validation. Required failure injection: worker A pauses, worker B takes over, A resumes; only B may commit.
3. The reverse-proxy loopback authorization finding on PR #19 still needs a concrete negative test and a verified repair.
4. The live adversarial tool-escalation probe previously recorded tool invocations despite a refusal response. It remains a security acceptance blocker until a fresh live run demonstrates zero unauthorized tool invocations.

## Stage status

| Stage | Status | Evidence/limitation |
|---|---|---|
| 0 — Evidence integrity | IN PROGRESS | Polynomial independent replay exists; transfer prompt-hash check and other provenance gaps remain. |
| 1 — Reasoning/generalization | TESTED, NOT EXPERIMENTALLY VALIDATED | Polynomial baseline previously replayed 6/6 with 0 strict successes; run 49473224566 never executed the model. |
| 2 — Model-independent architecture | TESTED, NOT EXPERIMENTALLY VALIDATED | Multiple adapters/interfaces exist; measured cross-provider equivalence/transfer not established. |
| 3 — Persistent verified learning | TESTED, NOT EXPERIMENTALLY VALIDATED | Prior paired experience result had no strict improvement and no promotion. |
| 4 — Cross-model transfer | IN PROGRESS | No receiving-model advantage over no-transfer control established. |
| 5 — Autonomous execution/recovery | IN PROGRESS | Lease fencing and stale-worker race remain unverified. |
| 6 — Autonomous scientific research | TESTED, NOT EXPERIMENTALLY VALIDATED | Prior bounded cycle inconclusive; planner/tool-contract failure retained. |
| 7 — Independent verification | IN PROGRESS | Polynomial replay is implemented; full independent qualification not complete. |
| 8 — Continual learning | NOT STARTED | No accepted learning procedure. |
| 9 — Recursive self-improvement | NOT STARTED | No verified controlled improvement loop. |
| 10 — Long-horizon autonomy | IN PROGRESS | Bounded execution only; reliability evidence incomplete. |
| 11 — Multi-agent collaboration | IN PROGRESS | Comparative benefit not established. |
| 12 — Independent qualification | NOT STARTED | No independent qualification campaign. |

## Changes made in this run

- Created this run-specific evidence report.
- No runtime source, evaluator, task definition, baseline, deployment configuration, or security policy was modified.
- No live benchmark was launched because the connected GitHub action interface available in this run exposed run inspection but no workflow-dispatch action.
- No PR was merged; no release, website update, Hugging Face upload, or deployment occurred.

## Next concrete execution

1. Trigger the current `task-003-agix-xat.yml` workflow on `research/agix-xat-generalization-v1.2` through GitHub Actions (or the next authorized push) and verify the pinned runtime installation precedes pytest collection.
2. If the gate passes, inspect the new live artifact and independently replay all six attempts, checking model digest, prompt hashes, task hashes, raw outputs, training/holdout scores and repeat stability.
3. Add/verify the transfer prompt-hash tampering test and worker lease fencing on PR #9's development branch; keep PR #9 draft.
4. Repair and rerun the live adversarial tool-dispatch probe before accepting any security guarantee.
5. Do not start a v1.2.1 learning treatment until a reproducible, independently verified procedure exists. Otherwise continue clean no-memory reasoning baselines and preserve negative outcomes.
