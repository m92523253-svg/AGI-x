---
title: AGI-XAT 2.0 — Experimental Research Platform
emoji: 🧪
colorFrom: yellow
colorTo: red
sdk: static
pinned: false
license: apache-2.0
---

# AGI-XAT 2.0 — Experimental Research Platform

AGI-XAT is an experimental platform for evaluating bounded task execution, persistent experience retrieval, independent verification, and controlled research workflows.

**This project does not claim to be proven Artificial General Intelligence (AGI).** Its claims are limited to specific, reproducible experiments with frozen tasks, evaluators, model identities, raw attempts, and explicit acceptance rules.

## Latest inspected evidence

### Paired experience-learning holdout

The latest fully inspected paired run is [49015688383](https://github.com/m92523253-svg/AGI-x/actions/runs/49015688383), artifact ID `16634453430`.

| Arm | Full successes | Mean score |
|---|---:|---:|
| No-experience control | 0/6 | 0.000 |
| Retrieved-experience treatment | 5/6 | 0.833 |

All six task-instance pairs passed task hash, task version, evaluator, model identity and model-digest checks. All six treatment attempts retrieved the intended historical experience. However, treatment performance was not repeat-stable: one seed failed in the first repetition and passed in the second. The preregistered strict-improvement gate therefore **failed**. This is promising task-specific evidence, not an accepted robust learning result.

A follow-up planner fix now constrains the first learning turn to one dependency-free echo action and the corrected-feedback turn to a bounded arithmetic action. The fresh paired rerun [49067392548](https://github.com/m92523253-svg/AGI-x/actions/runs/49067392548) is queued; its result must be inspected before updating this claim.

### Frozen 0.2.1 benchmark comparison

The latest fully inspected 60-versus-60 comparison is [49014886648](https://github.com/m92523253-svg/AGI-x/actions/runs/49014886648), artifact ID `16635212807`. It used 30 paired task/seed instances, two repetitions, ten domains, and the same model-weight blob at run level.

| Domain | Frozen 0.2.1 mean | 2.x mean | Difference |
|---|---:|---:|---:|
| Adaptability | 0.000 | 1.000 | +1.000 |
| Autonomy | 0.000 | 1.000 | +1.000 |
| Creativity | 0.000 | 0.815 | +0.815 |
| Learning | 0.000 | 0.500 | +0.500 |
| Memory | 0.667 | 0.333 | -0.333 |
| Metacognition | 0.000 | 0.000 | 0.000 |
| Planning | 0.667 | 1.000 | +0.333 |
| Reasoning | 0.667 | 0.167 | -0.500 |
| Scientific research | 0.000 | 1.000 | +1.000 |
| Self-correction | 1.000 | 1.000 | 0.000 |

Baseline repeat stability was 30/30; candidate repeat stability was 24/30. The candidate had two domain-level mean regressions (memory and reasoning). This is a descriptive comparison of this benchmark, not a statistical significance test or an aggregate intelligence score. The baseline used Ollama `/api/generate`; the candidate used `/api/chat`. The model-weight digest matched at run level, but attempt-level digest capture was incomplete in this run. A fresh current-head comparison is queued at [49067389726](https://github.com/m92523253-svg/AGI-x/actions/runs/49067389726).

### Autonomous research

The latest fully inspected model-designed cycle is [49015700993](https://github.com/m92523253-svg/AGI-x/actions/runs/49015700993), artifact ID `16635046391`. The model-generated proposal passed the bounded design validator and all 12 attempts were recorded. However, baseline attempts selected a non-allowlisted `structured_output` tool; the treatment had one success out of six and was not repeat-stable. The hypothesis outcome was INCONCLUSIVE. The corrected first-turn planner constraints are included in the next queued autonomous cycle [49067392537](https://github.com/m92523253-svg/AGI-x/actions/runs/49067392537). No successful autonomous research-and-learning cycle is claimed yet.

### Cross-model transfer and strategy promotion

The latest inspected transfer experiment is [49014886503](https://github.com/m92523253-svg/AGI-x/actions/runs/49014886503), artifact ID `16635351499`. Two distinct model identities and immutable weight digests were paired against identical holdout prompts and task instances; independent replay checks passed. Both models scored 0/18. Cross-session memory transfer was not included, and no verified procedure was available to transfer. **Cross-model learning transfer has not been demonstrated.**

The previous strategy-promotion experiment had equal baseline and candidate means (1.000 each). Independent replay passed, but no strict improvement occurred and no strategy was promoted.

### Persistent storage

The controlled cross-session memory experiment [49016243600](https://github.com/m92523253-svg/AGI-x/actions/runs/49016243600), artifact ID `16634144608`, passed for SQLite and JSON storage. It verified store reopening between independent writer and reader adapters, explicit shared-namespace retrieval, and default session isolation. It used a deterministic provider, so it validates storage/runtime behavior—not live-model memory recall quality. SQLite is single-host storage; JSON-file storage is not a distributed multi-writer system.

## Implemented engineering controls

- Provider-independent model adapter and routing interfaces.
- Bounded task execution, model/tool budgets, and explicit tool allowlists.
- Persistent episodic memory with provenance and namespace isolation.
- SQLite and JSON memory backends with lifecycle and restart tests.
- Experience retrieval and failure-diagnosis metadata.
- Independent arithmetic result verification.
- Strict planner validation, typed tool arguments, and fail-closed execution.
- Bounded research design validation and operator-gated activation.
- Independent replay and strategy-promotion acceptance gates.
- Model identity and digest capture in live evidence.

## Current engineering validation

- Task 003 CI [49067394243](https://github.com/m92523253-svg/AGI-x/actions/runs/49067394243): 120 tests passed; one existing Starlette/httpx deprecation warning.
- Real-runtime integration [49067394275](https://github.com/m92523253-svg/AGI-x/actions/runs/49067394275): 44 integration tests passed, including the new learning first-turn constraint test; controlled SQLite/JSON memory experiment, Compose validation, container build, and standalone service smoke test completed.
- Latest branch: `research/agix-xat-2.0-stage3`.
- Review pull request: [PR #9](https://github.com/m92523253-svg/AGI-x/pull/9), still draft and unmerged.
- Frozen 0.2.1 baseline remains unchanged.

## Limitations and publication status

- Within-domain learning has promising positive runs but has not yet passed the strict repeat-stability gate on the latest inspected run.
- Cross-model transfer has not been demonstrated.
- Cross-session memory transfer has not been tested with independently verified procedures.
- Strategy evolution has not demonstrated strict improvement.
- A successful live end-to-end autonomous research-and-learning cycle remains unproven.
- The 60-versus-60 comparison contains material regressions and repeat instability.
- Live adversarial testing remains limited; it is not comprehensive red teaming.
- No independently administered multi-host replication or distributed consensus claim is made.
- This is not an AGI certification or claim of general intelligence.

The Hugging Face upload is **not yet complete**. This README is a publication draft in the GitHub branch. The approval-gated upload workflow requires an authenticated `HF_TOKEN` repository secret and an explicit publication confirmation. Do not treat this branch copy as a public Hugging Face release.

## Source and reproducibility

- GitHub source: https://github.com/m92523253-svg/AGI-x
- Development PR: https://github.com/m92523253-svg/AGI-x/pull/9
- Evidence is retained as GitHub Actions artifacts, identified above by workflow run and artifact ID.
- The release manifest and notes must be refreshed after the queued live experiments finish.
