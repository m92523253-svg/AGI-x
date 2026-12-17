# AGI-XAT GitHub Actions workflows

The workflows separate deterministic software regression, controlled runtime integration, live-model experiments, and Android build/instrumentation. These result classes must not be conflated.

## Core research workflows

- `task-003-agix-xat.yml`: Task 003 compilation, Ruff checks on repaired modules, legacy integration tests, and the repository regression suite; includes separately gated live polynomial baseline execution on its designated branch.
- `xat-runtime-integration.yml`: controlled real-runtime integration and cross-session memory persistence tests.
- `xat-full-baseline.yml`: frozen baseline multi-seed execution and reproducibility evidence.
- `xat-phase1-24-attempt-acceptance.yml`: bounded affected-domain acceptance/regression.
- `xat-v2-domain-regression.yml`: candidate domain regression scorecards.
- `xat-v2-comparison.yml`: paired frozen-baseline/candidate comparison.
- `xat-paired-report-only.yml`: report generation from already-produced paired evidence.

## Live research and verification workflows

- `xat-live-experience-learning.yml`: paired no-retrieval/retrieval experiment.
- `xat-live-verified-learning-transfer.yml`: independent verification, procedure promotion, and gated cross-model transfer.
- `xat-live-autonomous-research.yml`: bounded autonomous research design/execution.
- `xat-live-transfer-holdouts.yml`: transfer holdout execution.
- `xat-live-adversarial-acceptance.yml`: deterministic adversarial suites plus separately reported live probes.

Live-model jobs require pinned local model identity/digest and explicit budgets. A failed promotion gate is a valid negative research outcome; it must not be weakened to make the workflow green. A live adversarial probe failure remains a failure even when the deterministic unit suite passes.

## XAT application and distribution workflows

- `publish-agix-xat-hf.yml`: separately gated Hugging Face workflow; this documentation change does not invoke it.
- `xat-release-prep.yml`: release preparation and packaging checks.

Additional Android/browser workflows are present in the repository and their run artifacts are catalogued in [the AGI-XAT artifact index](../../docs/AGI-XAT/ACTIONS_ARTIFACT_INDEX.md).

## Operational rules

- Keep baseline and candidate branches distinct.
- Preserve raw artifacts and checksums for every live run.
- Do not publish, deploy, or merge automatically.
- CI success means the workflow's specified checks passed; it does not certify AGI-XAT or establish learning.
