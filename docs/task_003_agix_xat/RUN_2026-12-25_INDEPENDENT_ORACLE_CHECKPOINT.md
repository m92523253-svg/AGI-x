# AGI-XAT 2.0 — 2026-12-25 Stage 0/1 engineering checkpoint

## Repository state

- Repository: `m92523253-svg/AGI-x`
- Active branch: `research/agix-xat-generalization-v1.2`
- Code head at checkpoint: `7b813de86ed273c390c1d743a10c1f8c1bec988f`
- Frozen baseline: `baseline/agix-xat-0.2.1-live`, last recorded SHA `ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74`; not modified.
- PR #9 remains draft/open and unmerged.
- Historical 1.1.0 task and evaluator were not modified.

## Work completed

1. Added `agix_xat/polynomial_replay_oracle.py` (`2fa6247`): a separate seeded task reconstruction and exact-rational polynomial parser/evaluator. It does not import `agix_xat.experimental_tasks` or `agix_xat.generalization`.
2. Rewired `scripts/verify_polynomial_generalization_artifact.py` to call `reconstruct_case` and `evaluate_candidate` from the independent oracle (`1ca43b3`).
3. Added deterministic differential tests (`87b1fe1`) and aligned edge-case rejection semantics in the oracle (`4b294c1`).
4. Expanded differential cases for malformed JSON object envelopes and oversized integer coefficients (`7b813de`).

Files changed:
- `agix_xat/polynomial_replay_oracle.py` (new)
- `scripts/verify_polynomial_generalization_artifact.py`
- `tests/test_agix_xat_generalization_v1_2.py`

The oracle independently rebuilds the seeded polynomial data, prompt, task hash, training and hidden holdout pairs. It parses expressions into exact `Fraction` coefficient vectors and recomputes scores from raw model text. The verifier no longer imports the production task builder or invokes `task.evaluate`.

## Verification status

The GitHub Actions Task 003 workflow was triggered by each code commit. Because commits were pushed in quick succession, intermediate runs were cancelled/superseded:

- Run [51798850524](https://github.com/m92523253-svg/AGI-x/actions/runs/51798850524), commit `2fa6247`: still in progress at last inspection; setup, compilation and Ruff completed, AGI-XAT test step was running. This predates verifier rewiring and later tests.
- Run [51798863711](https://github.com/m92523253-svg/AGI-x/actions/runs/51798863711), commit `1ca43b3`: cancelled.
- Run [51798882452](https://github.com/m92523253-svg/AGI-x/actions/runs/51798882452), commit `87b1fe1`: cancelled.
- Run [51798942328](https://github.com/m92523253-svg/AGI-x/actions/runs/51798942328), commit `4b294c1`: cancelled/superseded.
- Run [51798992689](https://github.com/m92523253-svg/AGI-x/actions/runs/51798992689), commit `7b813de`: pending at last inspection; no job logs available yet.

Therefore, no test-pass claim is made for the independent oracle integration. The new differential tests cover 50 deterministic seeds across valid, partial, malformed, division-by-zero, unsupported and coefficient-overflow candidates. CI must confirm them.

## Experiment evidence

No new live model experiment was launched. The last established no-memory baseline remains the six-attempt Qwen 2.5 3B Ollama run documented in the 2026-12-24 audit: mean score 0.1666666667, strict successes 0/6, repeat-score stability true. That is baseline performance only, not learning evidence.

## Current acceptance

| Area | Status | Decision |
|---|---|---|
| Seed reconstruction and exact-rational independent oracle | IMPLEMENTED, NOT VERIFIED | Code and tests committed; latest CI pending |
| Artifact replay wiring | IMPLEMENTED, NOT VERIFIED | Production evaluator import removed from verifier path |
| Stage 0 overall evidence integrity | IN PROGRESS | Independent mathematical replay still awaits CI and adversarial artifact tests |
| Stage 1 reasoning/generalization | TESTED, NOT EXPERIMENTALLY VALIDATED | Existing baseline has 0/6 strict successes |
| Persistent learning / transfer | NOT STARTED | No accepted paired treatment-control procedure |
| Overall acceptance | NOT ACCEPTED | Insufficient independent and experimental evidence |

## Public methodology references reviewed 2026-12-25

- [Harvard Kempner Institute Computing Handbook — Reproducible Research](https://handbook.eng.kempnerinstitute.harvard.edu/s2_swe_for_research/reproducible_research.html), retrieved 2026-12-25: pin code/config/environment, record seeds and provenance, and rerun in clean environments.
- [IJCAI 2026 Reproducibility Guidelines](https://2026.ijcai.org/reproducibility/), retrieved 2026-12-25: provide exact data/tool specifications and distinguish credible from convincing reproducibility.

These references inform process design; they are not evidence of AGI-XAT capability.

## Next actions

1. Inspect run `51798992689` and fetch job logs when available.
2. Fix any differential mismatch without weakening tests.
3. Add adversarial artifact mutations (seed/task hash, prompt hash, holdout evidence, raw output and stored score) against the new oracle.
4. Verify the independent checker from a clean workflow invocation and preserve its output artifact.
5. Only then preregister a paired learning experiment. Do not treat a prompt hint or retrieved record as learned experience.
