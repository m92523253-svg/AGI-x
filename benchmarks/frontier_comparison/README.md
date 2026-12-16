# AGI-XAT Frontier Benchmark Programme

Status: **IN PROGRESS — inventory and infrastructure foundation only**  
Programme version: 0.1.0  
Created: 2026-12-16  
Repository: m92523253-svg/AGI-x  
Working branch: `research/frontier-benchmark-programme-2026-12`

## Purpose

Establish a reproducible, evidence-preserving evaluation of AGI-XAT against published frontier-model evaluations, with a separate controlled study of AGI-XAT's orchestration, memory, planning, verification, tools, and learning mechanisms.

This is an engineering benchmark, not a consciousness or sentience test and not evidence of proven AGI.

## Non-negotiable controls

1. The AGI-XAT 0.2.1 baseline is immutable. This programme must not change its source, task definitions, or historical results.
2. The GitHub repository is the source of truth. This branch is additive and must not be merged without explicit approval.
3. Do not publish AGI-XAT implementation details or progress to the public project website.
4. Preserve every attempt, including failures, timeouts, exclusions, and negative results.
5. Never substitute a missing model score with zero; use NOT TESTED, INCONCLUSIVE, or NOT COMPARABLE.
6. Distinguish native-model performance from system/orchestration performance.
7. Do not report a frontier model as tested until an authorized model endpoint was actually invoked and its configuration and raw output archived.
8. Do not report benchmark reproduction until dataset version, task access, license, evaluator, scoring procedure, and raw evidence are recorded.
9. Keep all execution bounded, sandboxed, read-only where appropriate, and permission-controlled.
10. Archive checksums and provenance for every run. Never put credentials or private benchmark data in Git.

## Programme layout

- `benchmark_registry/`: one entry per documented evaluation, including inaccessible evaluations.
- `methodology/`: common protocols, statistical analysis, model fairness, and benchmark-specific deviations.
- `adapters/`: model and tool adapters; secrets supplied only through protected runtime secrets.
- `harness/`: deterministic task orchestration, timeout handling, output capture, and scoring.
- `datasets/`: manifests and public dataset references only; do not commit restricted datasets.
- `task_manifests/`: versioned task IDs, splits, seeds, and sealed-set metadata.
- `experiments/`: immutable run configurations.
- `raw_results/`: generated locally or as protected CI artifacts; no fabricated or hand-edited outputs.
- `normalized_results/` and `statistics/`: derived outputs with scripts and provenance.
- `ablations/`, `safety/`, `failures/`: separate evidence tracks.
- `reports/`: evidence-backed reports.
- `scripts/` and `tests/`: reproducibility and integrity tooling.
- `checksums/`: SHA-256 manifests.
- `release/`: gated release candidate material.

## Inventory classifications

- **REPRODUCIBLE** — public tasks, procedure, and scoring are accessible and license-compatible.
- **PARTIALLY REPRODUCIBLE** — some tasks, scaffolding, settings, or scoring details are unavailable.
- **RESULTS-ONLY** — public score exists, but original evaluation cannot be independently reconstructed.
- **UNAVAILABLE** — insufficient public information or access for a valid evaluation.

The registry's initial classifications are provisional until an access and licensing audit is completed. Every benchmark named by the programme remains in the registry even if it cannot be run.

## Initial model reference points

Public claims are recorded separately from our own measurements:

- OpenAI GPT-6.3 Astra public announcement and system card: https://openai.com/index/introducing-gpt-6-3-astra/ and https://deploymentsafety.openai.com/gpt-6-3-astra
- Anthropic Claude Fable 5.2 public benchmark page and system card: https://www.anthropic.com/claude/fable and https://www.anthropic.com/system-cards
- API model documentation: https://developers.openai.com/api/docs/models/gpt-6.3-astra and https://platform.claude.com/docs/en/models/fable-5-2/overview

Published scores are not our reproduced results. See `benchmark_registry/published_scores.md` for the source-reported values captured at programme initialization.

## Execution order

1. Freeze and hash the exact AGI-XAT baseline and candidate commits.
2. Audit existing Stage 0–3 experiment evidence before running new tasks.
3. Complete benchmark registry and dataset/licensing access audit.
4. Build and test harness infrastructure with deterministic local fixtures.
5. Run available AGI-XAT baseline tasks and ablations with repeated paired trials.
6. Add authorized frontier-model adapters only when API access and billing authorization are available.
7. Reproduce public benchmarks in order of access and comparability.
8. Run sealed generalization, persistent-learning, transfer, scientific research, safety, and long-horizon experiments.
9. Independently re-run archived results and calculate checksums.
10. Publish a report only with explicit NOT TESTED / NOT COMPARABLE / INCONCLUSIVE dispositions.

## Initial execution report

See [`reports/programme_execution_001.md`](reports/programme_execution_001.md) for the evidence-backed status of the first implementation and historical AGI-XAT artifact audit.

## Current status

At initialization, no frontier API run has been performed by this programme. No GPT-6.3 Astra or Claude Fable 5.2 scores have been independently reproduced by AGI-XAT. Existing AGI-XAT experiments are historical evidence and must be imported with their original provenance, not silently represented as runs of this new programme.

The programme is **not complete**. Gates 1–10 are tracked in `methodology/acceptance_gates.md`.
