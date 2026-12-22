# AGI-XAT Stage 0–1 checkpoint — 2026-12-22

## Repository state

- Repository: `m92523253-svg/AGI-x`
- Active experimental branch: `research/agix-xat-generalization-v1.2`
- Current branch head at inspection: `d5576c3b9ec316813f18fed9368aebaca53cf54d`
- Latest code/test commit with completed CI: `1d42851aa1cd0327964b172075407e481861cd25`
- Head commit `d5576c3` is a documentation-only checkpoint commit after the tested code commit; no CI run was associated with that exact head in the current inspection.
- Frozen baseline branch `baseline/agix-xat-0.2.1-live`: not modified.
- PR #9 remains open, draft, and unmerged; head `5f4ecca6d8dda688847d062720028f77970f75f7`.
- No merge, deployment, publication, website update, Render action, security-policy change, or permission expansion was performed.

## Current CI and historical run checks

### Completed current verification

GitHub Actions run [50815030989](https://github.com/m92523253-svg/AGI-x/actions/runs/50815030989) completed successfully on commit `1d42851aa1cd0327964b172075407e481861cd25`.

- Task 003 test job: **success**.
- Python compilation step: **success**.
- Ruff static analysis step: **success**.
- AGI-XAT and repository regression test step: **success**.
- Live polynomial baseline job: **success**.
- The run's successful conclusion is evidence only for the workflow checks that executed; this report does not infer an unobserved test count from the run summary.

### Requested older runs

- [49473224540](https://github.com/m92523253-svg/AGI-x/actions/runs/49473224540): Task 003 test job completed successfully on the corrected test revision.
- [49473224566](https://github.com/m92523253-svg/AGI-x/actions/runs/49473224566): live-baseline job failed in its deterministic test gate. Runtime/model setup and the live experiment steps were skipped; no model experiment artifact was produced. It is a test/import failure, not a model reasoning result. The later successful live baseline in run 50815030989 supersedes it for current baseline measurement.
- Both historical runs used the same head `beb7f52610aa20c9980b49a41e85e50f120174ab`; the corrected test gate in 49473224540 passed, while the paired live workflow's separate test gate in 49473224566 failed before model setup. Preserve the discrepancy; do not label the failed run as model failure.

## Work verified

Commits on the active branch:
- `159e2181038e4155fb48d19e98dbde88334f126c` — stage 0–1 audit report update.
- `1d42851aa1cd0327964b172075407e481861cd25` — deterministic evaluator boundary tests.
- `d5576c3b9ec316813f18fed9368aebaca53cf54d` — documentation checkpoint.

The current evaluator tests cover exact fractional rational coefficients, equivalent polynomial forms, numerator/denominator coefficient bit bounds, degree overflow after multiplication, and simplified expressions within the supported degree. Existing tests also cover unsupported AST constructs, division by zero, invalid powers, seed determinism, and holdout prompt leakage.

The independent replay implementation is present at `scripts/verify_polynomial_generalization_artifact.py`. It reconstructs each randomized task from the seed, checks the reconstructed prompt and task hashes, verifies raw prompt/output checksums, recomputes evaluator scores from raw model outputs, validates runtime-failure envelopes, checks model identity consistency, and recomputes aggregate score/repeat stability. It is a separate replay code path, but still imports the task builder/evaluator module; it is not an independently implemented second evaluator.

## Live no-memory baseline — run 50815030989

- Run: [50815030989](https://github.com/m92523253-svg/AGI-x/actions/runs/50815030989)
- Artifact: [agix-xat-polynomial-v1.2-50815030989](https://github.com/m92523253-svg/AGI-x/actions/runs/50815030989/artifacts/17444381405)
- Artifact ID: `17444381405`
- GitHub artifact ZIP digest: `sha256:9234901c8e7b3a8ec392ef500a53a0d7aca1583c9f86fec9fae75db664769815`
- Independently computed downloaded ZIP SHA-256: `9234901c8e7b3a8ec392ef500a53a0d7aca1583c9f86fec9fae75db664769815`
- Raw baseline JSON SHA-256 (also matches the JSON sidecar): `1c432de805a0c18bd9e34738fa9cf6cdd13a8053e3a51cc036ad1a755518ae2e`
- Raw artifact source commit: `1d42851aa1cd0327964b172075407e481861cd25`
- Task: `XAT-02-POLYNOMIAL-INDUCTION-001`, version `1.2.1`
- Evaluator: `polynomial-exact-and-heldout-v1`
- Model: `ollama / qwen2.5:3b`
- Model digest: `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`
- Seeds: 101, 211, 307; repetitions: 2; attempts: 6.
- Memory reads: zero by configured budget; this is a no-memory baseline, not a learning treatment.

### Recomputed result

- Attempt count: **6/6**.
- Mean score: **0.16666666666666666**.
- Strict successes: **0/6**.
- Repeat-score stability: **true** (same per-seed score in both repetitions; this is not evidence of competence).
- Independent replay JSON: `passed: true`; 6 expected, 6 observed, 6 replayed; no replay errors; replayed mean 0.16666666666666666; 0 strict successes.
- Artifact identity validation: true for all six attempts.
- The artifact ZIP was downloaded and inspected. Its GitHub digest matches the independently computed ZIP hash. The raw JSON's embedded SHA-256 sidecar matches the independently computed raw JSON hash. The ZIP contains the raw attempts, checksum sidecar, replay result, SQLite run database, and Ollama log.

Attempt-level classification:
- Seed 101, repetitions 1 and 2: model returned the same syntactically valid but incorrect expression; 1/4 training and 0/2 holdout matches each; score 0.125.
- Seed 211, repetition 1: model returned a placeholder-like expression `find_the_polynomial_rule`; 0/4 training and 0/2 holdout matches; score 0.0. Runtime completed, so this is a model response/evaluator failure.
- Seed 211, repetition 2: no model output; recorded `wall_time_budget_exceeded`; score 0.0. This is a runtime timeout, not a reasoning response.
- Seed 307, repetitions 1 and 2: same incorrect expression; 1/4 training and 1/2 holdout matches; score 0.375.

The run therefore contains **five model responses** (none strictly correct) and **one timeout**. This replaces the older 0/6 summary from run 50599500115 for the latest measured baseline; do not conflate the two experiments.

## Failure and correction record

- The test-development failure in run 49472536623 was a faulty substring assertion, not a product failure; it was corrected by parsing training inputs.
- Run 49473224566 failed before the model stage, and produced no experiment artifact. Preserve it as a test/import failure.
- Run 50815030989 passed both test and live-baseline jobs and produced a complete six-attempt artifact.
- The current branch head `d5576c3` is newer than the tested code commit `1d42851`; its documentation-only change has not itself been covered by a new CI run.

## Stage status and acceptance

| Area | Status | Acceptance |
|---|---|---|
| Stage 0 — seeded task identity, provenance fields, raw capture and replay | TESTED, NOT EXPERIMENTALLY VALIDATED | Replay and hash checks passed; no trusted external signature/immutable registry. |
| Stage 0 — adversarial artifact replay tests | TESTED, NOT EXPERIMENTALLY VALIDATED | Test gate passed; coordinated rewriting of artifact plus hashes remains outside the trust boundary. |
| Stage 1 — randomized polynomial reasoning/generalization | TESTED, NOT EXPERIMENTALLY VALIDATED | 0/6 strict successes; mean 0.1667; one timeout and five incorrect model responses. |
| Persistent verified learning | NOT STARTED | No preregistered paired treatment/control procedure or positive treatment effect. |
| Cross-model transfer | NOT STARTED | No receiving-model improvement over a no-transfer control. |
| Overall programme acceptance | **NOT ACCEPTED** | Evidence does not support learning, transfer, or general-intelligence claims. |

## Next concrete tasks

1. Add an explicit independent trust anchor to the replay CLI: require expected source commit and expected model identity from the CI environment, and bind artifact verification to those external values. Current verifier supports these expected values in its Python API, but the current workflow invocation does not supply them; duplicated fields inside one JSON document are not an external trust anchor.
2. Test malformed JSON, rational equivalence, degree overflow, division by zero, coefficient bounds, deterministic seeds and holdout leakage with explicit assertions in the test suite. Preserve the existing strict checks.
3. Fix the timeout protocol as a preregistered runtime budget; report timeouts separately from model accuracy. Do not tune the budget after observing individual outcomes without documenting the protocol change.
4. After verifier and baseline procedure are fixed, preregister a genuine no-memory versus verified-experience paired experiment. No hand-written hint may be represented as learned experience.
5. Compare a second backend only when resources and credentials are already available; pin provider, model and digest for every attempt.

Do not advance to persistent learning or cross-model transfer until Stage 1 has sufficient verified baseline evidence and a valid paired protocol.
