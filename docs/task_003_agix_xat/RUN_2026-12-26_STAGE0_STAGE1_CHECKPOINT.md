# AGI-XAT 2.0 — 2026-12-26 Stage 0/1 checkpoint

## Live repository audit

- Repository: `m92523253-svg/AGI-x`
- Active branch: `research/agix-xat-generalization-v1.2`
- Code head after this run's fix: `46f6fc7de1459bb2b5de82117ac8c8b9f2a3bad7`
- Frozen baseline `baseline/agix-xat-0.2.1-live`: `ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74`, unchanged.
- PR #9: open, draft, unmerged.
- Historical task/evaluator 1.1.0: not modified.
- No deployment, publication, or public-site update.

## Work and diagnosis

The separate exact-rational replay oracle and verifier integration from 2026-12-25 were inspected. The latest CI run before this checkpoint, [51798992689](https://github.com/m92523253-svg/AGI-x/actions/runs/51798992689), failed before pytest because Ruff found a test import defect:

- An inner `import json` was unused in `test_independent_oracle_reconstructs_production_tasks_without_importing_them`.
- The same function later referenced `json` from a different test function, where that local name was undefined.
- Ruff reported F401 and two F821 errors. This was a test-code/lint defect, not a polynomial reasoning failure and not a failure of the mathematical oracle itself; pytest was skipped.

Correction committed as `46f6fc7de1459bb2b5de82117ac8c8b9f2a3bad7`:
- Moved `json` import to module scope.
- Removed the unused function-local import.
- No assertions or acceptance criteria were weakened.

## CI

- Prior run [51798850524](https://github.com/m92523253-svg/AGI-x/actions/runs/51798850524), commit `2fa6247`: passed, but predates verifier rewiring and later differential/adversarial tests; it does not validate the final oracle integration.
- Run [51798992689](https://github.com/m92523253-svg/AGI-x/actions/runs/51798992689), commit `7b813de`: failed Ruff; test step skipped.
- New run [51957319480](https://github.com/m92523253-svg/AGI-x/actions/runs/51957319480), commit `46f6fc7`: queued at checkpoint time; no test result yet.

## Experiments

No new live model experiment was launched. The most recent established no-memory polynomial baseline remains the prior six-attempt Qwen 2.5 3B experiment: mean score 0.1666666667 and 0/6 strict successes. This is baseline performance only, not learning evidence.

## Acceptance

| Area | Status | Decision |
|---|---|---|
| Independent exact-rational oracle | IMPLEMENTED, NOT VERIFIED | Awaiting CI on integrated implementation |
| Artifact replay wiring | IMPLEMENTED, NOT VERIFIED | New checker path uses separate oracle module |
| Stage 0 evidence integrity | IN PROGRESS | Need passing integrated CI plus adversarial artifact mutation coverage |
| Stage 1 reasoning/generalization | TESTED, NOT EXPERIMENTALLY VALIDATED | Existing live baseline has 0/6 strict successes |
| Persistent learning / cross-model transfer | NOT STARTED | No accepted paired treatment-control evidence |
| Overall acceptance | NOT ACCEPTED | No promotion justified |

## Next actions

1. Inspect run `51957319480` and its job log; confirm Ruff passes and pytest actually executes.
2. If differential tests reveal mismatches, investigate oracle semantics without loosening the production evaluator.
3. Add adversarial mutations for raw output, prompt checksum, seed, instance hash, holdout evidence, model identity and aggregate score.
4. Verify the checker in a clean CI invocation and preserve its replay artifact.
5. Only after independent verification is stable, preregister a paired no-memory versus verified-experience experiment.

No learning, transfer, or AGI capability claim is made.
