# AGI-XAT 2.0 — 2026-12-31 Stage 0 CI correction

## Repository and branch
- Repository: `m92523253-svg/AGI-x`
- Active branch: `research/agix-xat-generalization-v1.2`
- Corrective commit: `42c48e21bfbe99869452ed5ec3a61fd3a4510f29`
- Parent: `e3cc808b829ec7715b1421767cc8960535265e9e`
- Historical baseline branch and task 1.1.0 were not modified.
- PR #9 remains open/draft/unmerged. No merge, deployment, publication, website update, or Render action.

## Inspected CI evidence
Run [52761414284](https://github.com/m92523253-svg/AGI-x/actions/runs/52761414284), head `e3cc808b829ec7715b1421767cc8960535265e9e`:
- Job `test` failed in Ruff step 8; pytest step 9 was skipped.
- Exact defect: Ruff F811 reported duplicate definition of `test_independent_replay_rejects_source_commit_mismatch` at lines 576 and 824.
- The live polynomial baseline job was skipped because it depends on the failed test job.
- This is a test-source/lint failure, not a model reasoning failure or evaluator failure.

## Correction
Changed only `tests/test_agix_xat_generalization_v1_2.py`:
- Removed the redundant second definition of the source-commit mismatch test.
- Preserved the earlier test and the newly added coordinated identity rewrite and self-contained consistency/authenticity boundary tests.
- No assertion was weakened or removed from the unique test coverage.

## Verification status
- The corrective commit has been created.
- CI for `42c48e21` must be inspected before claiming Ruff or pytest success.
- No new live baseline artifact is available from run 52761414284 because the baseline job was skipped.
- Prior baseline artifact remains [18056738513](https://github.com/m92523253-svg/AGI-x/actions/runs/52311861280/artifacts/18056738513), with six attempts, 0/6 strict successes, mean score 0.10416666666666667, repeat stability false, six replayed and zero replay errors. It is not evidence of learning.

## Stage decisions
| Area | Status | Decision |
|---|---|---|
| Duplicate test defect | Corrected, awaiting CI | Do not count as verified until rerun |
| External provenance binding | IMPLEMENTED, NOT VERIFIED | New tests still need successful CI |
| Replay integrity | TESTED, NOT EXPERIMENTALLY VALIDATED | Prior six-attempt artifact replay only |
| Stage 0 evidence integrity | IN PROGRESS | Protected archival attestation still absent |
| Stage 1 reasoning/generalization | TESTED, NOT EXPERIMENTALLY VALIDATED | Prior 0/6 strict successes; repeat stability false |
| Persistent learning | NOT STARTED | No qualifying paired treatment/control |
| Cross-model transfer | NOT STARTED | No qualifying receiving-model experiment |
| Overall acceptance | NOT ACCEPTED | No promotion justified |

## Next concrete task
Inspect the Actions run triggered by `42c48e21`. If it passes, add fault-injection coverage for raw response replacement, recomputed checksums, duplicate/missing attempts, and altered aggregates. If it fails, fix the exact reported defect without weakening checks. Do not begin a learning claim or cross-model comparison until the replay protocol and experiment controls are independently verified.
