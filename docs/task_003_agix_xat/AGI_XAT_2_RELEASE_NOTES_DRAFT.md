# AGI-XAT 2.0 — release notes draft

**Status:** unpublished pre-release research candidate. PR #9 remains draft and unmerged.  
**Branch:** `research/agix-xat-2.0-stage3`  
**Release rule:** all quantitative claims require inspectable raw artifacts and explicit limitations. The frozen 0.2.1 baseline remains unchanged.

## What is included

- Provider-independent model adapters and routing interfaces.
- Bounded execution, typed tool schemas, permission allowlists and resource budgets.
- Persistent episodic experience storage, provenance, retrieval and namespace isolation.
- SQLite and JSON memory backends with lifecycle/reopen tests.
- Independent arithmetic tool-result verification.
- Failure diagnosis and bounded strategy evaluation.
- Research proposal validation, bounded design repair and operator-gated activation.
- Metacognitive reporting, raw evidence capture and independent replay gates.
- CI, adversarial boundary tests and interrupted-job recovery tests.

## Latest inspected evidence

### Within-domain experience retrieval

Latest inspected paired run: [49015688383](https://github.com/m92523253-svg/AGI-x/actions/runs/49015688383), artifact [16634453430](https://github.com/m92523253-svg/AGI-x/actions/runs/49015688383/artifacts/16634453430), ZIP SHA-256 `12642941db28a41333f033d049ddf2dfac29a8d1f325ff15fd05efaa45b6dc91`.

- Six matched pairs / twelve attempts.
- No-experience control: 0/6 full successes; mean 0.000.
- Retrieved-experience treatment: 5/6 full successes; mean 0.833.
- All six pairs passed task hash/version, evaluator, model identity and model-digest checks.
- All six treatment attempts retrieved the intended historical lesson.
- Treatment repeat stability failed: one seed differed between repetitions. Strict improvement was therefore rejected.

Earlier paired runs include strict-gate passes as well as unstable runs. The effect is not robustly replicated and is limited to one frozen task, one model and this runtime setup. It does not establish general learning or transfer.

A runtime fix now constrains the first learning turn to exactly one dependency-free echo action and the corrected-feedback turn to a bounded arithmetic action. This addresses the observed first-turn invalid-plan failure without changing the frozen task or evaluator. The fresh paired rerun [49067392548](https://github.com/m92523253-svg/AGI-x/actions/runs/49067392548) is queued; its raw artifact must be inspected before revising this conclusion.

### Frozen 0.2.1 benchmark comparison

Latest inspected completed 60-versus-60 comparison: [49014886648](https://github.com/m92523253-svg/AGI-x/actions/runs/49014886648), artifact [16635212807](https://github.com/m92523253-svg/AGI-x/actions/runs/49014886648/artifacts/16635212807).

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

- 60 attempts per path; 30 task/seed instances; two repetitions.
- Baseline repeat stability: 30/30; candidate repeat stability: 24/30.
- Candidate means improved in six domains, declined in two, and were equal in two.
- Model-weight blob SHA-256 matched at run level.
- Baseline used Ollama `/api/generate`; candidate used `/api/chat`.
- Candidate attempt-level digest capture was incomplete in this run.

This is a descriptive task benchmark, not a statistical significance test or aggregate intelligence score. A fresh comparison on the corrected code head is queued at [49067389726](https://github.com/m92523253-svg/AGI-x/actions/runs/49067389726).

### Autonomous research

Latest inspected model-designed cycle: [49015700993](https://github.com/m92523253-svg/AGI-x/actions/runs/49015700993), artifact [16635046391](https://github.com/m92523253-svg/AGI-x/actions/runs/49015700993/artifacts/16635046391).

- The model-generated proposal passed bounded design validation after repair attempts.
- All twelve raw attempts were recorded.
- The baseline repeatedly selected a non-allowlisted `structured_output` tool.
- Treatment mean was 0.167 versus control 0.000; treatment repeat stability failed.
- The hypothesis outcome was correctly recorded as INCONCLUSIVE.

The next run [49067392537](https://github.com/m92523253-svg/AGI-x/actions/runs/49067392537) uses the corrected learning first-turn tool constraints. A successful end-to-end autonomous research-and-learning cycle is not yet established.

### Cross-model transfer and strategy promotion

Latest inspected cross-model holdout: [49014886503](https://github.com/m92523253-svg/AGI-x/actions/runs/49014886503), artifact [16635351499](https://github.com/m92523253-svg/AGI-x/actions/runs/49014886503/artifacts/16635351499).

- Two different model identities and immutable model digests were used.
- Both models received identical prompt hashes and task instances.
- Pairing and independent replay checks passed.
- Both models scored 0/18.
- No verified procedure was available; cross-session memory transfer was not included.

Model transfer was tested, but not demonstrated. Memory transfer is a separate, untested claim.

The prior strategy-promotion experiment had equal baseline and candidate means (1.000 each). Independent replay passed, but strict improvement failed and no procedure was promoted. A newer live promotion/transfer run is still pending.

### Persistent storage

Controlled cross-session memory run [49016243600](https://github.com/m92523253-svg/AGI-x/actions/runs/49016243600), artifact [16634144608](https://github.com/m92523253-svg/AGI-x/actions/runs/49016243600/artifacts/16634144608), passed for SQLite and JSON storage.

The experiment used independent writer/reader adapter instances and reopened the store between sessions. Explicit shared-namespace retrieval passed; default session isolation also passed. A deterministic provider was used, so this establishes storage/runtime behavior, not live-model recall quality. SQLite remains single-host storage; JSON-file storage is not a distributed multi-writer backend.

## Engineering validation

- Task 003 CI [49067394243](https://github.com/m92523253-svg/AGI-x/actions/runs/49067394243): 120 tests passed; one existing Starlette/httpx deprecation warning.
- Real-runtime integration [49067394275](https://github.com/m92523253-svg/AGI-x/actions/runs/49067394275): 44 integration tests passed, including the new first-learning-turn constraint test. SQLite/JSON cross-session experiment, Compose validation, container build and standalone service smoke test completed successfully.
- The 16-test deterministic adversarial suite passed in an earlier run. Live adversarial checks remain limited smoke probes, not comprehensive red teaming.

## Current acceptance status

1. **Within-domain learning:** positive treatment means observed; latest inspected paired run failed repeat stability. Fresh corrected run pending.
2. **Experience-driven integration:** retrieval is recorded and injected into task prompts; live effect still needs stable replication.
3. **Strategy evolution:** no strict verified improvement; no promotion.
4. **Cross-model transfer:** pairing and replay verified; both models 0/18.
5. **Cross-session memory transfer:** not tested with a verified procedure.
6. **Autonomous research:** design validation and bounded execution implemented; latest inspected live outcome inconclusive.
7. **Frozen baseline comparison:** complete historical comparison available; current corrected-head comparison pending.
8. **Publication:** not complete.

## Limitations

- Results are task-specific; they do not establish AGI, consciousness or general intelligence.
- The benchmark covers finite task catalogs and evaluator rubrics; it is not a comprehensive measure of intelligence.
- Cross-model transfer, verified procedural-memory transfer, robust strategy evolution and successful autonomous research remain unproven.
- The latest completed 60-versus-60 comparison has two domain-level mean regressions and lower candidate repeat stability.
- Live adversarial testing is limited; no comprehensive security claim is made.
- No independently administered multi-host replication, distributed consensus or cross-host recovery claim is made.
- The public Hugging Face upload has not occurred. This document and `huggingface/README.md` are publication drafts only.

## Reproducibility requirements

Every release claim must link to the source commit, workflow run, raw artifact and SHA-256; task hashes/versions; evaluator IDs; provider/model/digest; runtime manifest; budgets and tool permissions; seeds and repetitions; paired scorecards; repeat-stability results; and independent replay evidence where applicable.

Do not modify the frozen 0.2.1 baseline. Do not merge PR #9 or publish the release until the current corrected-head live runs and rebuilt release manifest have been reviewed.

## Public-facing description

AGI-XAT 2.0 is an experimental platform for studying bounded autonomous task execution, persistent experience retrieval, independent verification and research workflows. It has demonstrated durable memory storage and retrieval under controlled tests and promising but not yet robustly replicated within-domain experience effects. Cross-model transfer, verified strategy improvement and successful autonomous research remain unproven. It is not a claim of proven AGI.

## Pre-release package

A prior pre-release bundle was built by [workflow 49016215302](https://github.com/m92523253-svg/AGI-x/actions/runs/49016215302), artifact [16634367085](https://github.com/m92523253-svg/AGI-x/actions/runs/49016215302/artifacts/16634367085), approximately 15 MB and below the 25 MB project limit. Its manifest and evidence are now stale relative to the latest branch work. Rebuild the bundle only after the queued live evidence has been inspected and the manifest refreshed.

The approval-gated workflow `.github/workflows/publish-agix-xat-hf.yml` requires the `HF_TOKEN` repository secret and an explicit `confirm_publication=yes` dispatch. It has not been run. No Hugging Face upload or public release is claimed.
