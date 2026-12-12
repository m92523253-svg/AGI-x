# AGI-XAT 2.x paired comparison — Run 48942092696

**Status:** Candidate execution completed; automated comparison step failed; raw evidence uploaded and independently inspected.  
**Date:** 2026-12-12  
**Research branch:** `research/agix-xat-persistent-autonomy`  
**Candidate commit:** `81fa1c4634dfe422676e896e337df332814ceabe`  
**Frozen baseline:** `baseline/agix-xat-0.2.1-live`, commit `ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74`

## Executive result

All six candidate run files were produced and contain 10 attempts each: **60/60 candidate attempts exist**. Each of the 60 candidate attempts matches the corresponding baseline task ID, task version, evaluator ID, and frozen task-instance hash. The candidate manifest confirms the same Ollama model-weight digest as the baseline.

The automated workflow is marked **failed**, but not because the benchmark execution failed. The benchmark execution and model verification steps succeeded. The paired-comparison script then stopped immediately with:

```
ModuleNotFoundError: No module named 'agix_xat'
```

The artifact-upload step still succeeded. I independently recomputed the scorecards and repeat-stability figures directly from the six candidate JSON run files and the six frozen baseline JSON run files. Those figures are reported below; they are not the output of the failed automated comparison script.

## Execution and provenance

| Check | Result |
|---|---|
| Candidate run files | 6 of 6 |
| Candidate task attempts | 60 of 60 |
| Candidate run status | All six completed |
| Seeds / repetitions | 11, 23, 37 / 2 |
| Task catalog Git blob | `9840824826b4d61ee3b476ad778253a9142c2bcc` on both branches |
| Pinned runtime archive Git blob | `de2c010dde7530b3cc68343d9a5b453cf38f8584` on both branches |
| Paired task-instance hashes | 60 of 60 matched |
| Paired task IDs, versions, evaluator IDs | 60 of 60 matched |
| Model | `qwen2.5:3b` via Ollama |
| Model-weight SHA-256 | `5ee4f07cdb9beadbbb293e85803c569b01bd37ed059d2715faa7bb405f31caa6` |
| Baseline model-weight SHA-256 | Same digest |
| Ollama version | `0.40.22` |
| Temperature / context | 0.0 / 4096 tokens |
| Candidate API / baseline API | `/api/chat` / `/api/generate` |
| Candidate memory backend | SQLiteMemoryStore, session namespace scope |

The API-envelope difference is material: the weights, model tag, task instances and evaluator IDs match, but the two versions did not use the same Ollama endpoint. Treat this as a paired engineering comparison, not a bitwise-identical inference-protocol experiment.

## Per-domain paired scorecards

Scores are means over six attempts per domain (one task per domain, three seeds, two repetitions). Delta is candidate minus baseline.

| Domain | Baseline | 2.x candidate | Delta |
|---|---:|---:|---:|
| Reasoning | 4/6 (0.667) | 6/6 (1.000) | +0.333 |
| Learning | 0/6 (0.000) | 0/6 (0.000) | +0.000 |
| Memory | 4/6 (0.667) | 0/6 (0.000) | -0.667 |
| Adaptability | 0/6 (0.000) | 1/6 (0.167) | +0.167 |
| Creativity | 0/6 (0.000) | 0/6 (0.000) | +0.000 |
| Scientific research | 0/6 (0.000) | 0/6 (0.000) | +0.000 |
| Autonomy | 0/6 (0.000) | 0/6 (0.000) | +0.000 |
| Planning | 4/6 (0.667) | 6/6 (1.000) | +0.333 |
| Self-correction | 6/6 (1.000) | 0/6 (0.000) | -1.000 |
| Metacognition | 0/6 (0.000) | 0/6 (0.000) | +0.000 |

No aggregate AGI score is calculated. The tasks and evaluators are domain-specific and the development catalog has only one task per domain.

## Repeat stability

The comparison checks each seed/task pair across its two repetitions (30 pairs per version).

| Measure | Frozen baseline | 2.x candidate |
|---|---:|---:|
| Task-instance hashes stable | 30/30 | 30/30 |
| Scores identical across repetitions | 30/30 | 29/30 |

The sole candidate score instability was **adaptability, seed 11**: the task-instance hash matched across repetitions, but one repetition scored 0 and the other scored 1. The other 29 candidate seed/task pairs had identical scores across repetitions.

## Main observed failure patterns in 2.x

- **Learning:** all six attempts failed; observed planner failures include duplicate node IDs.
- **Memory:** 0/6 passed the benchmark's cross-turn memory evaluator despite the SQLite memory store being configured. The separate cross-session storage integration experiment is not a substitute for this benchmark result.
- **Adaptability:** one success; the other five did not pass.
- **Scientific research:** all six failed, due to wall-time exhaustion or invalid/truncated plan output.
- **Autonomy:** all six failed; observed causes include missing explicit dependency edges and risk-policy rejection.
- **Self-correction:** all six failed; observed plans were rejected by the LOW-only risk policy (MEDIUM/HIGH nodes).
- **Metacognition:** all six failed; observed output validation errors.

These are benchmark outcomes and observed failure categories, not claims that the architecture is incapable of the domains.

## Artifact and checksums

- [GitHub Actions run](https://github.com/m92523253-svg/AGI-x/actions/runs/48942092696)
- [Candidate evidence artifact](https://github.com/m92523253-svg/AGI-x/actions/runs/48942092696/artifacts/16603554053)
- Candidate artifact SHA-256: `bbe07861136408a7ebc95a74cce9778ffd0822f287bbc7a39fdd0cedcd4a1eaf`
- [Frozen baseline artifact](https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751/artifacts/16601269877)
- Baseline artifact SHA-256: `654cd6503d5e7da46003bbbe2afb2d99ced1d7099a9bc1c7d7626173c119e9d0`

The candidate artifact contains all six raw run JSON files, both SQLite databases, and the runtime manifest. The raw evidence should be retained with this report.

## Required follow-up

1. Fix the comparison script's repository import path so `agix_xat` is importable when invoked as `python scripts/xat_compare_runs.py`.
2. Rerun the comparison/report step against the already-uploaded artifact; do not rerun the model benchmark merely to repair this packaging/import error unless validation reveals a data issue.
3. Preserve the failed workflow record and this evidence-backed manual comparison; do not overwrite or alter the frozen 0.2.1 baseline.
4. Keep adversarial acceptance as a separate gate.

**Conclusion:** The six-run live 2.x candidate benchmark did execute successfully and produced all 60 attempts. It showed gains in reasoning and planning, a small adaptability gain, and regressions in memory and self-correction against the frozen baseline. The automated comparison publication step failed due to a Python import-path defect; the above paired results were independently recomputed from the archived raw evidence. This is not evidence of AGI and is not a pass of the overall AGI-XAT acceptance suite.
