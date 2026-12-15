# AGI-X three-minute technical demo

**Status:** Prepared draft; clean-checkout execution not yet verified.  
**Repository:** https://github.com/m92523253-svg/AGI-x  
**Research implementation:** https://github.com/m92523253-svg/AGI-x/tree/research/agix-xat-2.0-stage3

## What this demo is meant to show

AGI-X is an experimental research platform. AGI-XAT is its benchmark/research track. The demo should show how a bounded task is constructed, executed, scored, and replayed, including failure. It must not present a scripted success as a live model result.

## Three-minute flow

**0:00–0:30 — Project and boundaries**

Open the main README. Explain that AGI-X is experimental and does not claim proven AGI. Show the separation between the platform and AGI-XAT research branch.

**0:30–1:00 — Research task**

Open the Stage 3 polynomial task report:
https://github.com/m92523253-svg/AGI-x/blob/research/agix-xat-2.0-stage3/docs/task_003_agix_xat/AGI_XAT_POLYNOMIAL_GENERALIZATION_V1_2_0.md

Show task ID XAT-02-POLYNOMIAL-INDUCTION-001, version 1.2.1, evaluator identity, deterministic seed generation, training/hidden-holdout split, exact rational evaluator and strict success definition.

**1:00–1:45 — Live run record**

Open the workflow:
https://github.com/m92523253-svg/AGI-x/actions/workflows/task-003-agix-xat.yml

The recorded live baseline used Ollama qwen2.5:3b, seeds 101/211/307, two repetitions and six attempts. Mean descriptive score was 0.1042; strict successes were 0/6; repeat stability was false. Present this as a negative baseline, not a success story.

**1:45–2:30 — Independent replay**

Show the replay verifier source:
https://github.com/m92523253-svg/AGI-x/blob/research/agix-xat-2.0-stage3/scripts/verify_polynomial_generalization_artifact.py

Explain that it reconstructs seeded tasks, checks prompt/output hashes, recomputes exact evaluator scores, checks model identity and verifies summary statistics. Clarify that this is an in-repository deterministic verifier, not an external third-party audit.

**2:30–3:00 — Limitations and invitation**

Show the Phase 2 frozen acceptance criteria and explain that verified procedural learning, cross-session transfer and cross-model transfer remain unproven. Invite developers to reproduce the negative baseline, challenge the evaluator, inspect failures and submit focused fixes.

## Reproduction commands

The canonical main-branch README currently documents:

    git clone https://github.com/m92523253-svg/AGI-x.git
    cd AGI-x
    python -m venv .venv
    python -m pip install -e '.[dev]'
    PYTHONPATH=src pytest -q

**Important:** do not publish these as verified working commands yet. The inspected main tree has no src/ directory while pyproject.toml expects src-based package discovery. First fix the source-layout mismatch and demonstrate a clean install from a fresh clone.

The polynomial workflow itself is an automated GitHub Actions path on a research branch and requires a live Ollama model pull. A local reproduction guide must pin the exact research commit, runtime archive, Ollama version, model digest, task seeds, dependencies and raw artifact retrieval steps before it is promoted as a copy-paste demo.

## Evidence links

- Main README: https://github.com/m92523253-svg/AGI-x/blob/main/README.md
- Stage 3 release/acceptance report: https://github.com/m92523253-svg/AGI-x/blob/research/agix-xat-2.0-stage3/docs/task_003_agix_xat/AGI_XAT_2.0_STAGE3_RELEASE.md
- Phase 2 frozen criteria: https://github.com/m92523253-svg/AGI-x/blob/research/agix-xat-persistent-autonomy/docs/task_003_agix_xat/AGI_XAT_PHASE_2_FROZEN_ACCEPTANCE_CRITERIA.md
- Current research PR: https://github.com/m92523253-svg/AGI-x/pull/9


## New paired regression demonstration (2026-12-15)

A stronger task-specific demonstration is now available through [paired frozen-baseline run 49496041218](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041218) and [artifact 16862421889](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041218/artifacts/16862421889).

The run freshly executed 60 frozen-baseline and 60 Stage 3 candidate attempts across ten development domains, using three seeds and two repetitions. Both arms were stable on 30/30 task/seed pairs. The candidate recorded full success in nine of ten domains; metacognition remained 0/6. The result is descriptive and task-specific: there is one development task per domain, no aggregate intelligence score, and the baseline/candidate used different Ollama API endpoints. The run does not prove persistent learning or broad generalization.

For a balanced demonstration, show this positive regression alongside the negative polynomial-induction baseline and the failed persistent-learning and adversarial gates. Do not show only the positive table. Full details and checksums are in [AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md](AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md).
