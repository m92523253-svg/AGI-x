# AGI-XAT 2.0 — 2026-12-27 Stage 0/1 execution report

## Repository state

- Repository: `m92523253-svg/AGI-x`
- Active branch: `research/agix-xat-generalization-v1.2`
- Branch head at audit: `769beafeefdeb632df7ef8dbc5e15651e62c422d`
- Latest code change under test: `46f6fc7de1459bb2b5de82117ac8c8b9f2a3bad7`
- Frozen baseline: `baseline/agix-xat-0.2.1-live` at `ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74`, unchanged.
- PR #9: open, draft, unmerged.
- Historical task/evaluator 1.1.0: unchanged.
- No deployment, HF publication, public-site change, Render action, or merge.

## Fresh CI result

Run [51957319480](https://github.com/m92523253-svg/AGI-x/actions/runs/51957319480), head `46f6fc7`, completed successfully on 2026-12-26.

Test job:
- Ruff: **All checks passed**.
- Pytest: **323 passed, 33 warnings**, 14.58 seconds.
- Compilation: passed.
- No test failures.

Live polynomial baseline job:
- CPU-only Ollama; workflow log explicitly reports no NVIDIA/AMD GPU.
- Model pull, inference, raw artifact upload and independent replay all completed.
- Replay verifier output: `passed=true`, 6 expected/observed/replayed attempts, 0 replay errors.
- Replayed strict successes: 0.
- Replayed mean score: 0.10416666666666667.
- Repeat stability: false.

## Artifact audit

Artifact: [agix-xat-polynomial-v1.2-51957319480](https://github.com/m92523253-svg/AGI-x/actions/runs/51957319480/artifacts/17915746510)

- Artifact ID: `17915746510`
- GitHub artifact digest / downloaded ZIP SHA-256: `0a29598e4261fa5f82262641c68b423b6c1dfd040e58897000d1889ffee8c2cb`
- Raw baseline JSON SHA-256: `33b2fbf27b3be89e2a4d5a84cae8cdced5dca80d650422439f29004c50b823a9`
- Sidecar SHA-256 matches the raw JSON digest.
- Independent replay JSON SHA-256: `febc6dc5f23c74ac0d6d59ac20c5f79ccd83e25b3198bf5670dbacdf139f11ed`
- Ollama log SHA-256: `5145d5545d47a7b26625c24b027127ad3f7dcebcd6355f2b78f3807d9af3b69a`
- SQLite database contains 6 `xat_runs` and 6 `xat_attempt_checkpoints`; no job rows.

Model identity:
- Provider: Ollama
- Model: `qwen2.5:3b`
- Digest: `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`
- Source commit embedded in artifact: `46f6fc7de1459bb2b5de82117ac8c8b9f2a3bad7`
- Seeds: 101, 211, 307; two repetitions each.
- Attempt identities valid: true.

Attempt results (recomputed independently):
| Repetition | Seed | Score | Training matches | Holdout matches | Status |
|---:|---:|---:|---:|---:|---|
| 1 | 101 | 0.000 | 0/4 | 0/2 | failure |
| 1 | 211 | 0.000 | 0/4 | 0/2 | failure |
| 1 | 307 | 0.125 | 1/4 | 0/2 | partial |
| 2 | 101 | 0.000 | 0/4 | 0/2 | failure |
| 2 | 211 | 0.125 | 1/4 | 0/2 | partial |
| 2 | 307 | 0.375 | 1/4 | 1/2 | partial |

Aggregate: **0/6 strict successes**, mean **0.1041666667**, repeat stability **false**. The raw model outputs are preserved in the artifact. These are model reasoning outcomes, not timeouts.

## Engineering result

The separate oracle in `agix_xat/polynomial_replay_oracle.py` reconstructs the v1.2.1 task from each seed and independently parses/evaluates expressions using exact rational coefficient vectors. The artifact verifier calls that oracle rather than the production task evaluator.

The successful CI run verifies the integrated checker and current test suite. It does not prove that every conceivable coordinated artifact forgery is detected. In particular, the current checker still relies on the workflow's external expected-identity/source-commit inputs for the trust boundary; the artifact alone is not a cryptographic attestation. CI workflow provenance and uploaded artifact retention are not equivalent to an independently signed third-party attestation.

The earlier Ruff defect on run [51798992689](https://github.com/m92523253-svg/AGI-x/actions/runs/51798992689) was corrected in `46f6fc7`; it was a test import/lint defect, not a model failure. Run 51957319480 confirms the correction.

## Acceptance

| Area | Status | Decision |
|---|---|---|
| Independent polynomial replay oracle | TESTED, NOT EXPERIMENTALLY VALIDATED | CI and differential tests pass; broaden adversarial mutation matrix |
| Artifact replay integration | TESTED, NOT EXPERIMENTALLY VALIDATED | Six attempts independently replayed with no errors |
| Stage 0 evidence integrity | IN PROGRESS | External trust anchor/signature and coordinated-tampering tests remain |
| Stage 1 reasoning/generalization | TESTED, NOT EXPERIMENTALLY VALIDATED | Latest baseline 0/6; mean 0.1042; repeat stability false |
| Persistent learning | NOT STARTED | No paired treatment/control |
| Cross-model transfer | NOT STARTED | No receiver-model transfer test |
| Overall acceptance | NOT ACCEPTED | No promotion justified |

## Next concrete work

1. Add coordinated-tampering tests for prompt and output plus their hashes, task seed/hash, model identity copies, attempt score and aggregate summaries.
2. Add a negative test proving missing external model identity or source-commit binding cannot produce a passed attestation result in the CI invocation.
3. Add a documented, independently provisioned trust anchor (for example a CI-generated signed provenance statement); do not call a self-reported checksum a signature.
4. Review polynomial identifiability: four training points for degree up to three are sufficient only under stated distinct-input and exact integer-polynomial assumptions; explicitly test unique interpolation and hidden holdout separation.
5. Investigate low scores and unstable repeat outcomes without tuning prompts against the fixed evaluation seeds. Any prompt/protocol change requires a new preregistered evaluation version.
6. Do not begin a learning or cross-model transfer claim until the verifier and experiment protocol are accepted.

No learning, transfer, or AGI capability claim is made.
