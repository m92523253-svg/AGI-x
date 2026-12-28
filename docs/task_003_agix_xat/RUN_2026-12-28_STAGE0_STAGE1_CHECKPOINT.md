# AGI-XAT 2.0 — 2026-12-28 Stage 0/1 checkpoint

## Repository audit

- Repository: `m92523253-svg/AGI-x`
- Active branch: `research/agix-xat-generalization-v1.2`
- Current head: `dd2966e057bc71388c4fe95d06b0c278ce4e962b`
- Previous branch head: `5c14d685fc0ae3fb89f463834d77413c2fb35517`
- Frozen baseline: `baseline/agix-xat-0.2.1-live` at `ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74`, unchanged in this audit.
- PR #9: open, draft, unmerged; head `5f4ecca6d8dda688847d062720028f77970f75f7`.
- Historical 1.1.0 task/evaluator: not modified.
- No deployment, public-site update, Render action, HF publication, or merge.

## Current code/test change

Commit: `dd2966e057bc71388c4fe95d06b0c278ce4e962b`

Changed file:
- `tests/test_agix_xat_generalization_v1_2.py`

Added `test_four_distinct_training_points_identify_the_degree_three_polynomial`. For 128 deterministic seeds it:
- reconstructs the case using the independent replay oracle;
- asserts four pairwise-distinct training inputs and two distinct, disjoint holdout inputs;
- computes exact Lagrange interpolation with `fractions.Fraction`;
- checks recovered coefficients equal the generated integer coefficients;
- computes the Vandermonde determinant as the product of pairwise input differences and asserts it is nonzero;
- verifies the recovered polynomial reproduces both holdout values.

This tests the mathematical identifiability condition: over a field, four distinct input coordinates uniquely determine a polynomial of degree at most three. It does not establish that a model can infer the polynomial.

## CI status

Latest successful full run remains [51957319480](https://github.com/m92523253-svg/AGI-x/actions/runs/51957319480), head `46f6fc7de1459bb2b5de82117ac8c8b9f2a3bad7):
- test job: success;
- Ruff: success;
- pytest: 323 passed, 33 warnings;
- compilation: success;
- live baseline job: success;
- replay: six expected/observed/replayed attempts, zero replay errors.

The new test commit `dd2966e` has no matching Actions run in the inspected branch run list or commit push-event run lookup. Therefore the new 128-seed identifiability test is **not yet CI-verified**. Do not attribute the previous 323-test result to this new commit.

## Last live experiment

Run [51957319480](https://github.com/m92523253-svg/AGI-x/actions/runs/51957319480), artifact ID `17915746510`.

- Model: Ollama `qwen2.5:3b`
- Digest: `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`
- Seeds: 101, 211, 307; two repetitions each.
- Strict successes: 0/6.
- Mean score: 0.10416666666666667.
- Repeat stability: false.
- ZIP SHA-256: `0a29598e4261fa5f82262641c68b423b6c1dfd040e58897000d1889ffee8c2cb`.
- Raw JSON SHA-256: `33b2fbf27b3be89e2a4d5a84cae8cdced5dca80d650422439f29004c50b823a9`.
- Replay JSON SHA-256: `febc6dc5f23c74ac0d6d59ac20c5f79ccd83e25b3198bf5670dbacdf139f11ed`.

These results are a no-memory model baseline, not a learning experiment.

## External research note

A 2026 study on oracle failures and configuration-dependent LLM-agent evaluation recommends known-answer controls and injected oracle faults, and shows why a replayed score can be wrong even when the archived output looks consistent: https://www.alphaxiv.org/abs/2610.16067v2

A 2026 study on feedback-driven test generation reports that single-reference oracles can inflate apparent evolution gains and recommends placebo and independent-panel checks: https://arcxiv.org/abs/2608.19626

These are methodological inputs, not evidence about AGI-XAT performance.

## Acceptance

| Area | Status | Decision |
|---|---|---|
| Independent polynomial replay oracle | TESTED, NOT EXPERIMENTALLY VALIDATED | Previous CI passed; broader coordinated-fault battery remains |
| Artifact replay integration | TESTED, NOT EXPERIMENTALLY VALIDATED | Six-attempt replay passed in run 51957319480 |
| Four-point polynomial identifiability | IMPLEMENTED, NOT VERIFIED | New exact 128-seed test awaits CI |
| Stage 0 evidence integrity | IN PROGRESS | External trust-anchor/signature and coordinated-tampering coverage remain |
| Stage 1 reasoning/generalization | TESTED, NOT EXPERIMENTALLY VALIDATED | Latest baseline 0/6; mean 0.1042; repeat stability false |
| Persistent learning | NOT STARTED | No preregistered paired treatment/control |
| Cross-model transfer | NOT STARTED | No receiving-model transfer experiment |
| Overall acceptance | NOT ACCEPTED | No promotion justified |

## Next concrete tasks

1. Obtain CI execution for commit `dd2966e`; inspect actual pytest and Ruff logs.
2. Add coordinated-tampering cases for prompt/output plus recomputed hashes, seed/task hash, duplicated model identities, per-attempt scores and aggregate summaries.
3. Require explicit external identity and source-commit expectations in the verifier invocation; test missing and mismatched bindings as hard failures.
4. Define the provenance trust anchor separately from self-reported artifact checksums; do not label a checksum as a signature.
5. Keep the model protocol and evaluation seeds frozen until a preregistered experiment is approved. No learning or transfer claims.

No learning, transfer, or AGI capability claim is made.
