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

AGI-XAT is an experimental platform for evaluating bounded autonomous task execution, persistent experience retrieval, independent verification, and research workflows.

**This is not a claim of proven Artificial General Intelligence (AGI).** The project evaluates specific capabilities through reproducible tasks, frozen evaluators, raw attempts, model identity records, and independent checks.

## Current evidence

A paired within-domain experiment on frozen task `XAT-02-FEEDBACK-001` compared six no-experience control attempts with six attempts that retrieved a historical failure lesson:

| Arm | Full successes | Mean score |
|---|---:|---:|
| No-experience control | 0/6 | 0.000 |
| Retrieved-experience treatment | 4/6 | 0.667 |

All six pairs passed task-hash, evaluator, model-identity and digest checks. All treatment attempts retrieved the intended memory record. Neither arm regressed between its two repetitions.

A second paired run showed a higher treatment mean (5/6 versus 0/6; 0.833 versus 0.000), but treatment repeat stability failed. A third run scored 1/6 in treatment (mean 0.167 versus control 0.000) and failed repeat stability. A fourth run after passing explicit task-domain/turn context to the runtime achieved 4/6 treatment successes versus 0/6 control; both arms were repeat-stable and all six pairs passed integrity and no-regression checks. Two of four runs passed the full strict gate. Overall, the positive direction is promising but not yet robustly replicated. The result is limited to one task, one model and one experimental setup. It does not establish general learning, cross-domain transfer, cross-model memory transfer or AGI.

## What is implemented

- Provider-independent model routing.
- Bounded task execution and tool permissions.
- SQLite and JSON persistent memory backends.
- Namespace isolation and provenance tracking.
- Experience retrieval and failure diagnosis.
- Independent arithmetic tool-result verification.
- Typed scientific experiment design.
- Bounded strategy tournaments and independent promotion gates.
- Metacognitive reporting and operator-gated research activation.

## Known limitations

- Latest cross-model holdout scored 0/18 for each tested model; pairing and independent replay passed, but transfer was not demonstrated.
- Strategy promotion has not demonstrated a strict verified improvement: baseline and candidate both scored 1.000 and no procedure was promoted. A newer strategy/transfer rerun is still pending.
- Earlier autonomous research runs did not correctly isolate control and treatment arms. The corrected run's model-generated no-improvement hypothesis was incorrectly labelled supported despite a positive treatment result, and its evidence requirements waived paired regression checks. A stricter validator rejected a later proposal before execution; a bounded three-attempt design-repair loop is now being tested.
- A 60-versus-60 paired comparison against unchanged AGI-XAT 0.2.1 completed: candidate mean scores improved in seven domains and were equal in three, with two individual paired regressions. Baseline repeat stability was 30/30; candidate stability was 24/30. Model weights matched at run level, but candidate attempt-level digest metadata was missing; a rerun with digest propagation is underway.
- Latest affected-domain regression (24 attempts, run 49013414505): learning 5/6, mean 0.833, not repeat-stable; creativity 4/6, mean 0.889, repeat-stable; scientific research 6/6; autonomy 5/6, mean 0.833, not repeat-stable. All attempt-level model identities and digests passed. Remaining failures were one symbolic arithmetic expression and one ambiguous planner dependency. A rerun with the runtime domain/turn-context fix is pending.
- Tests do not prove multi-host replication, broad adversarial robustness or general intelligence.
- The public Hugging Face publication is a draft until a reviewed release artifact and authenticated publication are completed. The refreshed pre-release bundle is 15,025,724 bytes (<25 MB), but it is not a public HF upload.

## Reproducibility and source

- GitHub repository: https://github.com/m92523253-svg/AGI-x
- Development pull request: https://github.com/m92523253-svg/AGI-x/pull/9
- Paired experience experiment: https://github.com/m92523253-svg/AGI-x/actions/runs/49009495079
- Raw evidence artifact ID: `16632410939`
- Artifact ZIP SHA-256: `23fb3cb81570eed3df2332c17a69b17d0edbe85f7907bd5283e30b8f350f6dbc`

The frozen 0.2.1 benchmark baseline is preserved unchanged. Task 003 CI run 49013470255 passed 108 tests (one deprecation warning). The refreshed pre-release bundle is available as GitHub Actions artifact 16633420628: https://github.com/m92523253-svg/AGI-x/actions/runs/49012182735. Its inner ZIP SHA-256 is `02b25b1a782b23d723f1ad1974afc739c763babdb63cc22662be58c1c4115b55`. It is marked PRE_RELEASE_DRAFT_NOT_PUBLISHED. All claims should be read as task-specific experimental measurements, not intelligence certification.


A manual, approval-gated upload workflow is prepared at `.github/workflows/publish-agix-xat-hf.yml`. It requires a configured `HF_TOKEN` secret and an explicit `confirm_publication=yes`; it has not been run, and this Space README remains a draft in the GitHub branch.


Latest validation: Task 003 CI run [49015700989](https://github.com/m92523253-svg/AGI-x/actions/runs/49015700989) passed 120 tests (one Starlette/httpx deprecation warning). The next paired experience-learning run [49015688383](https://github.com/m92523253-svg/AGI-x/actions/runs/49015688383) and autonomous research run [49015700993](https://github.com/m92523253-svg/AGI-x/actions/runs/49015700993) are pending; no claims are made until their raw artifacts are inspected.


Autonomous research update: run [49015131137](https://github.com/m92523253-svg/AGI-x/actions/runs/49015131137) passed design validation and reached experiment execution, but the full 12-attempt evidence has not yet been accepted. A further run [49015700993](https://github.com/m92523253-svg/AGI-x/actions/runs/49015700993) is queued. This remains an unpublished draft.
