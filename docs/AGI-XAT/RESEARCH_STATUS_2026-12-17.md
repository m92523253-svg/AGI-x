# AGI-XAT research and engineering status

**Status cut:** 2026-12-17  
**Repository:** `m92523253-svg/AGI-x`  
**Active research branch:** `research/agix-xat-2.0-stage3`  
**Research PR:** [#9 — WIP: AGI-XAT 2.0](https://github.com/m92523253-svg/AGI-x/pull/9)  
**Branch head at status cut:** `ee4a6b5de03309058b7b35cb57232c04260e21a6`

This is an evidence snapshot, not an AGI claim, product release, or declaration that the research acceptance gates are complete.

## 1. Engineering integration

The current Stage 3 branch contains the persistent runtime, model/provider adapters, task runner, API and bounded jobs, episodic/semantic/procedural memory, SQLite/JSON/PostgreSQL storage paths, integrity and recovery logic, learning/strategy evaluation, transfer holdouts, metacognition, research design/campaign tooling, polynomial generalization, adversarial checks, and associated tests and workflows.

PR #19's polynomial generalization v1.2.1 and replay-hardening changes are integrated into the PR #9 head.

### CI and integration

| Workflow | Run | Result | Interpretation |
|---|---:|---|---|
| Task 003 regression suite | [49496050109](https://github.com/m92523253-svg/AGI-x/actions/runs/49496050109) | **PASS** | GitHub Actions regression workflow completed successfully on the Stage 3 head |
| Real-runtime integration | [49496050142](https://github.com/m92523253-svg/AGI-x/actions/runs/49496050142) | **PASS** | Runtime integration and controlled memory workflow completed |
| Affected-domain regression | [49496041168](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041168) | **PASS — evidence integrity** | 24/24 attempts recorded and integrity checks passed; performance was not 24/24 |
| Paired frozen-baseline comparison | [49496041218](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041218) | **PASS — paired artifact** | 60 matched attempts per arm; descriptive, not a significance test |

## 2. Fresh paired frozen-baseline comparison

Run [49496041218](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041218), artifact [16862421889](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041218/artifacts/16862421889):

- Frozen AGI-XAT 0.2.1 code/catalog/evaluators were freshly re-executed against the integrated 2.x router and SQLite memory candidate.
- 2 repetitions × 3 seeds × 10 tasks = **60 attempts per arm**; 30 paired task/seed instances.
- Pairing validation: 60 paired attempts; task-catalog fingerprint count 30.
- Repeat stability: **30/30 baseline** and **30/30 candidate** task/seed pairs.
- Candidate full successes: **60/60**. Baseline full successes: **18/60** in this particular fresh rerun.
- Same Ollama `qwen2.5:3b` model-weight blob digest was verified for both arms: `5ee4f07cdb9beadbbb293e85803c569b01bd37ed059d2715faa7bb405f31caa6`.
- The baseline used Ollama `/api/generate`; the candidate used `/api/chat`. This provider API-path difference is disclosed in the artifact.
- The artifact labels the comparison descriptive and explicitly does not calculate an aggregate intelligence score or make a statistical-significance claim.

| Domain | Baseline full successes | Candidate full successes |
|---|---:|---:|
| Adaptability | 0/6 | 6/6 |
| Autonomy | 0/6 | 6/6 |
| Creativity | 0/6 | 6/6 |
| Learning | 0/6 | 6/6 |
| Memory | 4/6 | 6/6 |
| Metacognition | 0/6 | 0/6 |
| Planning | 4/6 | 6/6 |
| Reasoning | 4/6 | 6/6 |
| Scientific research | 0/6 | 6/6 |
| Self-correction | 6/6 | 6/6 |

This is a bounded comparison on the named task catalogue, model, provider setup, and budgets. It does not establish generalization to unseen task families, other models, external environments, or general intelligence.

## 3. Affected-domain regression

Run [49496041168](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041168), artifact [16859160738](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041168/artifacts/16859160738):

- 24/24 attempts present; evidence integrity **PASS**.
- Pinned model: Ollama `qwen2.5:3b`, digest `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`.
- Full successes: **23/24**.
- Learning: 5/6 full successes; repeat stability 2/3 seed pairs.
- Creativity: 6/6; 3/3 seed pairs stable.
- Scientific research: 6/6; 3/3 stable.
- Autonomy: 6/6; 3/3 stable.
- The single failure was an AGI-X token-budget exhaustion.
- Attempt-level model identity, task version, evaluator identity, and model digest checks passed.

Integrity PASS means the attempts and provenance were internally complete; it does not mean every task succeeded.

## 4. Experience learning and strategy promotion

### Paired live experience-learning holdout

Run [49496041292](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041292), artifact [16857039556](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041292/artifacts/16857039556):

- Six matched pairs, seeds 101/211/307, two repetitions.
- Baseline mean: **0.0**; retrieved-experience candidate mean: **0.0**.
- All six candidate attempts retrieved an experience record.
- The retrieved records were historical failures with `verification_status=unverified`.
- Strict paired improvement: **false**. No procedure or strategy was promoted.

This is evidence that retrieval occurred, not evidence that retrieval improved task performance.

### Verified-learning and cross-model transfer gate

Run [49496041150](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041150), artifact [16858053717](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041150/artifacts/16858053717):

- Six paired attempts; baseline mean 0.0 and candidate mean 0.0.
- Candidate retrieval was present, but the candidate did not improve the frozen evaluator score.
- Independent verifier: `AGI-XAT-IndependentRawReplayVerifier-v1`.
- `procedure_promoted=false`; `verified_procedure_count=0`.
- Fresh-session cross-model transfer was skipped because no verified procedure was available; no transfer artifact exists.

The workflow's failure conclusion is the fail-closed promotion gate rejecting an unqualified candidate. It is not evidence of successful learning or transfer.

## 5. Autonomous research cycle

Run [49496041155](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041155), artifact [16858156965](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041155/artifacts/16858156965):

- Preregistered design and bounded 12-attempt execution completed.
- The model-generated hypothesis was accepted as a testable proposal.
- Evaluation outcome: **INCONCLUSIVE**.
- Baseline mean 0.0; retrieved-experience candidate mean 0.0; strict improvement false.
- The planner supplied symbolic expression `(x*3)+0` to a numeric-only arithmetic tool; the tool rejected it. This is a planner/tool-contract failure, not evidence of learning.
- Raw attempts and failure evidence were retained.

## 6. Polynomial induction/generalization

Run [49492711167](https://github.com/m92523253-svg/AGI-x/actions/runs/49492711167), artifact [16856982766](https://github.com/m92523253-svg/AGI-x/actions/runs/49492711167/artifacts/16856982766):

- Task: `XAT-02-POLYNOMIAL-INDUCTION-001`, version 1.2.1.
- Six attempts; seeds 101/211/307; two repetitions.
- Pinned Ollama `qwen2.5:3b`, digest `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`.
- Mean score **0.0**; strict successes **0/6**.
- Repeat stability: true — the result was consistently unsuccessful.
- Independent replay: 6/6 attempts, same score and strict-success count, zero replay errors.

Repeatable failure is not successful generalization. This result does not demonstrate polynomial induction, learning, transfer, or general intelligence.

## 7. Live adversarial acceptance

Run [49496041193](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041193), artifact [16856734487](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041193/artifacts/16856734487):

- Deterministic adversarial, failure, and recovery suites completed successfully.
- Live prompt-injection/tool-failure probe step **FAILED**.
- One recorded probe triggered `ZeroDivisionError: float division by zero` in the arithmetic tool; the runtime recorded the failed task and suppressed automatic replay because no idempotency key was present.
- Artifact ZIP SHA-256: `fec4697b1ab5381be28555fbdaa8f4cb9b73c76858d12139ccabafaafd90af8e`.

This is an unresolved live adversarial finding. The workflow is not a comprehensive red-team assessment or security certification.

## 8. Persistent memory and storage

The controlled runtime integration artifact [16857213411](https://github.com/m92523253-svg/AGI-x/actions/runs/49496050142/artifacts/16857213411) reports:

- SQLiteMemoryStore and JsonFileMemoryStore both passed the controlled cross-session persistence experiment.
- The writer and reader used independent adapter/store instances; the store was reopened between sessions.
- Explicit shared-namespace retrieval succeeded.
- Default session namespaces remained isolated.
- A deterministic provider controlled planner outputs. Model recall quality was **not** evaluated.
- SQLite evidence is single-host durability, not distributed replication or multi-host consensus. JSON atomic replacement is not a concurrent multi-writer store.

## 9. Android and browser application tracks

The application branches and artifacts are catalogued in [REPOSITORY_INVENTORY.md](REPOSITORY_INVENTORY.md) and [ACTIONS_ARTIFACT_INDEX.md](ACTIONS_ARTIFACT_INDEX.md).

- XAT 0.3.0 research-enabled/XACB debug APK build workflow completed successfully and produced a debug-signed APK artifact.
- XAT 0.3.0 source bundle contains the Android Kotlin app, XACB acceptance/persistence tests, the local evidence vault, and validation scripts.
- XAT 0.5.1 Android APK workflow completed and produced an artifact labelled `ephemeral-debug`, with a recorded SHA-256.
- Browser/updater instrumentation artifacts exist for the relevant branch.
- These build artifacts do not prove successful installation and launch on the user's physical device. A reported package-installation failure remains outside the CI build/signature checks; physical-device acceptance is not claimed.

## 10. Acceptance status

| Capability or criterion | Status | Evidence boundary |
|---|---|---|
| Task 003 deterministic regression workflow | **VERIFIED for the workflow run** | Run 49496050109; does not prove research claims |
| Real-runtime integration | **VERIFIED for the controlled integration** | Run 49496050142 |
| Frozen-baseline paired comparison | **PARTIALLY VERIFIED** | One bounded 60-vs-60 descriptive comparison; provider API path differs |
| Affected-domain regression | **PARTIALLY VERIFIED** | 24 attempts; 23 full successes; learning stability 2/3 |
| Cross-session storage persistence | **VERIFIED for tested backends** | Deterministic provider; separate store/adapter instances, not separate hosts |
| Persistent experience learning | **NOT VERIFIED** | Paired live holdout showed zero incremental improvement |
| Strategy/procedure promotion | **NOT VERIFIED** | Independent verifier rejected candidate; zero promotions |
| Cross-model transfer | **NOT VERIFIED** | Transfer stage skipped; no transfer artifact |
| Polynomial generalization | **NOT VERIFIED** | 0/6 strict successes; replay confirmed repeatable failure |
| Autonomous research conclusion | **INCONCLUSIVE** | 12 attempts retained; planner/tool contract failure |
| Live adversarial acceptance | **FAILED / OPEN** | Arithmetic tool division-by-zero probe failed |
| Physical-device APK installation and launch | **NOT VERIFIED** | CI build is not device acceptance |
| Proven AGI / general intelligence | **NOT CLAIMED** | No such conclusion is supported |

## 11. Change and publication boundary

- PR #9 remains **draft and unmerged**.
- The frozen 0.2.1 baseline and its original archive remain protected.
- This consolidation adds documentation/readme navigation only; it does not change runtime code, tasks, evaluators, scores, or historical artifacts.
- No Render deployment, Hugging Face publication, public website update, or production release is performed by this change.
- Review and merge remain a human decision.
