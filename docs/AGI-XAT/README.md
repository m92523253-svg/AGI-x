# AGI-XAT — AGI-X Awakening Test

**Parent repository:** [m92523253-svg/AGI-x](https://github.com/m92523253-svg/AGI-x)  
**Current research PR:** [#9 — AGI-XAT 2.0](https://github.com/m92523253-svg/AGI-x/pull/9)  
**Current research branch:** `research/agix-xat-2.0-stage3`  
**Status:** experimental research and engineering; acceptance remains open  
**Claim boundary:** no claim of proven AGI, universal intelligence, production readiness, or completed recursive self-improvement.

## Purpose

AGI-XAT evaluates observable capability under controlled, reproducible conditions. It separates reasoning, learning, memory, adaptability, creativity, scientific research, autonomy, planning, self-correction, and metacognition. The central research question is whether retained experience and verified strategies produce measurable improvements on appropriately controlled and held-out tasks.

Architecture, fluent explanations, persistence alone, successful CI, repeatability, or a high domain score do not independently establish general intelligence.

## Start here

1. [Research status — 17 December 2026](RESEARCH_STATUS_2026-12-17.md): latest inspected engineering and live-experiment outcomes, including negative and inconclusive results.
2. [Repository and branch inventory](REPOSITORY_INVENTORY.md): source areas, protected baseline, research branches, Android/browser tracks, and PR boundaries.
3. [Actions artifact index](ACTIONS_ARTIFACT_INDEX.md): raw benchmark, replay, memory, adversarial, APK, and instrumentation artifacts with run IDs and retention dates.
4. [Task 003 documentation](../task_003_agix_xat/README.md): mission, ten capability domains, task catalogue, design, architecture, contracts, release notes, and stage audit.
5. [Security verification](../security/README.md): controls exercised and residual risks.
6. [Code module guide](../../agix_xat/README.md), [script guide](../../scripts/README.md), and [test guide](../../tests/README.md).

## Project structure

| Path | Purpose |
|---|---|
| `agix_xat/` | Core XAT runtime, runner, tasks, adapters, API, jobs, research, learning, strategy and transfer logic |
| `agix_xat/v2/` | Version 2 contracts, memory backends/lifecycle, integrity, provider routing and runtime bridge |
| `scripts/` | Live experiment runners, report generation, replay verification and promotion tooling |
| `tests/` | Pytest regression, lifecycle, integrity, generalization and research tests |
| `xat_tests/` | Legacy/runtime API and adversarial integration tests |
| `.github/workflows/` | Deterministic CI and separately gated live-model workflows |
| `docs/task_003_agix_xat/` | Research protocol, architecture, task catalogue, reports and release documentation |
| `docs/security/` | Security verification scope and residual-risk disclosures |
| `huggingface/` | Hugging Face Space/repository publication metadata and README; publication is a separate gated activity |

## Evidence policy

- Keep AGI-XAT 0.2.1 and its historical artifacts unchanged.
- Keep candidate and baseline arms, task definitions, evaluator versions, model identity/digest, seeds, repetitions, prompts, outputs, and raw failure evidence traceable.
- Report timeouts, invalid outputs, failed tools, skipped transfers, and rejected promotion gates; do not hide them.
- Distinguish persistence, retrieval, task success, repeat stability, learning, strategy efficacy, cross-model transfer, and autonomous research.
- Independent replay verifies recorded task/evaluator outcomes; it does not convert repeated failure into success.
- Do not promote unverified memories or strategies.
- Do not publish internal progress to the public project website unless the project owner explicitly reverses that restriction.

## Current delivery boundary

The active AGI-XAT 2.0 work is kept on `research/agix-xat-2.0-stage3` and reviewed through draft PR #9. The branch is not merged into `main`. XAT Android/browser work remains on its own named branches and is indexed rather than force-merged into the research runtime. The public observatory branch is not modified by this consolidation.
