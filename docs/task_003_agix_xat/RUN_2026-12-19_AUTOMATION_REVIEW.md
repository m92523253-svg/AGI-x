# AGI-XAT 2.0 — Automation research run (2026-12-19)

## Repository inspection

- Repository: `m92523253-svg/AGI-x`.
- Active experimental branch: `research/agix-xat-generalization-v1.2`.
- Latest verified active-branch commit at inspection: `3ca633a73e2e52a1aa4579824f9ed5373295dbe7` (the Dec 18 evidence-report commit; branch comparison is 755 commits ahead / 2 behind the frozen baseline).
- Frozen baseline: `baseline/agix-xat-0.2.1-live`; no writes were made to it.
- PR #9 remains open, draft, unmerged; head `research/agix-xat-2.0-stage3` at `5f4ecca6d8dda688847d062720028f77970f75f7`.
- PR #19 remains merged into the Stage 3 development branch, not main.
- No newer Codex implementation response or fix commit is present in the fetched PR #9 discussion. The Dec 16 assignment remains outstanding.

## Current workflow and runner audit

The live polynomial job is embedded in `.github/workflows/task-003-agix-xat.yml`; the separately named `xat-live-polynomial-generalization.yml` is not present on this branch.

The current workflow file installs the pinned runtime in both the deterministic test job and the live job before their relevant test/model execution steps. This is a source-level correction only. No new run tied to the current branch head was returned by the available commit-workflow-run lookup, and the previously inspected live run 49473224566 still failed before model execution with `ModuleNotFoundError: No module named 'agix'`. It produced no artifact. The corrected deterministic run 49473224540 passed (7 unittest tests and 171 pytest tests; one warning).

The live runner currently returns process status 0 when attempt identity/pairing checks pass, even if every model attempt scores zero or fails. This can be valid for retaining a negative baseline, but workflow success must not be interpreted as model success. The artifact must report integrity/identity validity and experiment outcome as separate dimensions. Do not change this behavior without preserving negative-run artifacts and explicitly defining the two gates.

## PR #9 / Codex audit

The latest fetched PR #9 discussion contains the user's Dec 16 `@codex` assignment for:
1. comparing recomputed prompt SHA-256 against both the frozen expected prompt and recorded `attempt.prompt_sha256`, plus stored-hash-only tampering coverage;
2. transactional lease fencing across worker claim/checkpoint/retry/completion/recovery, including the worker-A pause / worker-B takeover / worker-A resume race.

No Codex-authored response, review, or implementation commit for this assignment appeared in the fetched discussion. The earlier Codex review findings on PR #19 remain relevant: reverse-proxy loopback authorization and stale-worker writes after lease takeover. Neither is accepted as fixed based on the evidence inspected here.

## Execution limitation

The connected GitHub actions exposed in this run support inspecting workflow runs, jobs, logs and artifacts, and rerunning failed jobs. They do not expose a workflow-dispatch action. No safe new code commit was available to trigger the push-only live polynomial job without introducing an unrelated source change. Therefore no new live model experiment was started and no old failed job was rerun against stale code.

## Stage decisions

| Stage | Status | Basis |
|---|---|---|
| 0 — Evidence integrity | IN PROGRESS | Polynomial replay exists; transfer prompt-hash field tampering gap remains outstanding on PR #9 branch. |
| 1 — Reasoning/generalization | TESTED, NOT EXPERIMENTALLY VALIDATED | Deterministic tests pass; last valid polynomial baseline remains 0/6 strict successes; subsequent live attempt never executed the model. |
| 2 — Model-independent architecture | TESTED, NOT EXPERIMENTALLY VALIDATED | Interfaces/adapters exist; cross-provider equivalence and transfer benefit are not established. |
| 3 — Persistent verified learning | TESTED, NOT EXPERIMENTALLY VALIDATED | Prior paired experience experiment showed no strict improvement and no promotion. |
| 4 — Cross-model transfer | IN PROGRESS | No receiving-model improvement over no-transfer control established. |
| 5 — Autonomous execution/recovery | IN PROGRESS | Transactional lease fencing and stale-worker takeover race remain unverified. |
| 6 — Autonomous scientific research | TESTED, NOT EXPERIMENTALLY VALIDATED | Previous bounded cycle was inconclusive. |
| 7 — Independent verification | IN PROGRESS | Polynomial replay is implemented; broader independent qualification is incomplete. |
| 8 — Continual learning | NOT STARTED | No accepted learning procedure. |
| 9 — Recursive self-improvement | NOT STARTED | No verified controlled improvement loop. |
| 10 — Long-horizon autonomy | IN PROGRESS | Only bounded execution evidence exists. |
| 11 — Multi-agent collaboration | IN PROGRESS | Comparative benefit not established. |
| 12 — Independent qualification | NOT STARTED | No independent qualification campaign. |

## Work completed this run

- Re-inspected active branch existence, branch comparison, PR #9 metadata and discussion, Task 003 workflow source, polynomial runner, and the previous research report.
- Confirmed the workflow source now provisions the pinned runtime before collection, but did not misrepresent this as a successful live rerun.
- Confirmed the current Codex assignment has no visible implementation response.
- Added this run-specific evidence record only. No runtime, evaluator, benchmark, security policy, baseline, deployment, or publication files were changed.

## Next concrete task

1. Obtain a new authorized workflow run on the active experimental branch and inspect the runtime-install/test gate before accepting the live baseline.
2. Complete the transfer prompt-hash tampering fix and lease-fencing race test on PR #9's development branch; keep the PR draft.
3. Trace the live adversarial tool dispatcher and prove zero unauthorized tool invocations in a fresh artifact.
4. Do not initiate a paired learning treatment until a verified v1.2 procedure exists; continue no-memory reasoning baselines and preserve all negative evidence.
