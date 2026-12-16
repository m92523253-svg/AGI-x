# PROMETHEUS Stage 2 — Autonomous Experimentation Pilot Report

**Experiment:** Unknown Universe — affine mechanism discovery  
**Execution date:** 2026-12-16  
**CI run:** [#49759194981](https://github.com/m92523253-svg/AGI-x/actions/runs/49759194981)  
**Executed commit:** `1cae0a0af16eaa72d17eabf85ab0ae5a5dafc664`  
**Evidence archive commit:** `da2a3f3d132844cde074fa752830a01940eebaf7`

## Research question

Can the algorithmic experimentalist distinguish competing candidate mechanisms through informative observations, compile the surviving hypothesis into a typed executable mechanism, and preserve verified knowledge for reuse in a fresh session?

## Preregistered scope

- Environment family: integer affine arithmetic.
- Candidate prior: multiplier 2–7; offset -9–12.
- Initial hypotheses per seed: 132.
- Candidate query inputs: -11, -7, -3, 1, 5, 9, 13.
- Maximum discovery experiments: 8.
- Sealed evaluator holdout: 6 cases per seed.
- Fresh-session replay: 4 new inputs per seed.
- Seeds: 431, 503, 719.
- Discovery method: active predictive disagreement / information gain per unit cost.
- The agent-facing view excludes both the seed and the seed-derived world identifier.
- The evaluator is first accessed by the orchestrator after the discovery trace completes.

## Results

| Seed | Discovered mechanism | Discovery queries | Holdout | Falsifier | CSG after restart | Fresh-session replay |
|---:|---|---:|---:|---:|---|---:|
| 431 | y = 4x − 9 | 2 | 6/6 | 6/6 | VERIFIED | 4/4 |
| 503 | y = 3x − 5 | 2 | 6/6 | 6/6 | VERIFIED | 4/4 |
| 719 | y = 4x − 6 | 2 | 6/6 | 6/6 | VERIFIED | 4/4 |

Aggregate:

- Discovery successes: 3/3.
- Initial candidate hypotheses: 132 per seed.
- Remaining candidate hypotheses after discovery: 1 per seed.
- Discovery observations independently replayed: 6.
- Sealed holdout cases: 18/18 passed.
- Fresh-session replay cases: 12/12 passed.
- Verified genomes recovered after closing and reopening SQLite: 3/3.
- No-genome controls independently rediscovered the rule using 2 queries per seed.

The no-genome control shows that the fresh-session baseline can rediscover the same rule. The stored genome condition demonstrates reuse without repeating the discovery queries. This is evidence of reduced rediscovery cost in this controlled environment, not evidence of broad learning or intelligence evolution.

## Independent artifact verification

The workflow uploaded a ZIP artifact. Its downloaded bytes were independently hashed and matched GitHub's artifact digest.

- ZIP SHA-256: `631de5574cdf40dffb21ff2a3677b8bd9ddc52be23979f00e884b543a3b6a1ea`
- Inner JSON SHA-256: `87f7fb0870def2bf4a765828d5dd803fee8f7c93d82d0827a8c8c3252fb9c50f`
- Archive: `experiments/results/prometheus-unknown-universe-20261216.zip`
- Checksum sidecar: `experiments/results/prometheus-unknown-universe-20261216.zip.sha256`

Independent replay recomputed the JSON checksum, matched each discovered multiplier and offset to evaluator-only ground truth, replayed all six discovery observations, replayed all 18 sealed holdout cases and all 12 fresh-session cases, and checked the recovered genome status.

## CI validation

Run #49759194981 completed successfully:
- Python compilation: passed.
- Ruff static analysis: passed.
- Legacy AGI-XAT unit tests: passed.
- Full repository regression suite: 400 passed, 33 warnings.
- Deterministic three-seed discovery campaign: passed.
- Evidence artifact upload: passed.

## Interpretation and limitations

This is a successful deterministic algorithmic discovery pilot in one bounded hypothesis family. It is not a live-model experiment. The prior contains the generating family and parameter ranges, so the result establishes discovery within that declared hypothesis class, not open-ended scientific discovery.

The evaluator is a separate capability from the discovery process, but both execute in the same Python process. This is not hardened process isolation or third-party verification. The falsifier searched the sealed holdout and found no counterexamples; it did not prove universal correctness or yet exercise rule drift and hidden exceptions.

Cross-model transfer, causal discovery, broad environment generalisation, model-independent learning, long-horizon capability growth and metacognitive planning remain unproven.

## Acceptance status

**Stage 2: EXPERIMENTALLY_DEMONSTRATED — arithmetic affine pilot only.**  
**Stage 3: EXPERIMENTALLY_DEMONSTRATED — restricted affine mechanism compilation in this pilot.**  
**Stage 4: INDEPENDENTLY_VERIFIED — three pilot CSGs under the isolated evaluator protocol.**  
**Stage 8: EXPERIMENTALLY_DEMONSTRATED — SQLite restart recovery and fresh-session reuse in this same-seed controlled setting.**

The broader stages remain open.
