# AGI-XAT evidence audit

**Evidence cut:** 2026-12-15 UTC  
**Current research head inspected:** ee4a6b5de03309058b7b35cb57232c04260e21a6  
**Research PR:** https://github.com/m92523253-svg/AGI-x/pull/9  
**Frozen baseline branch:** baseline/agix-xat-0.2.1-live (head ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74)

## Evidence interpretation

This audit distinguishes implementation, task-specific empirical results, reproducibility, in-repository raw replay, and independent third-party evidence. The polynomial verifier is independent of the model execution path but is part of the same repository and imports the benchmark task/evaluator implementation; it is not an external third-party verifier or attestation service.

| Capability | Implementation | Experiment | Reproducible | Independent evidence | Status |
|---|---|---|---|---|---|
| Provider-independent model routing | Provider protocol, registry/router and Ollama/OpenAI-compatible adapters on research branch | CI and mocked adapter tests; paired live comparison | Partly; pinned model and run manifests exist | In-repository tests; no third-party replication | IMPLEMENTED / EMPIRICAL, bounded |
| Cross-session storage persistence | SQLite and atomic JSON stores; namespace/provenance | Reopen-store tests and a controlled storage artifact reported in readiness report | Yes for local deterministic storage behavior | In-repository tests only | IMPLEMENTED / NUMERICAL, storage behavior only |
| In-context learning / feedback application | Task and runtime paths implemented | Frozen 24-attempt retests | Repeated task-specific results | Raw attempt review reported; no third-party replication | EMPIRICAL: learning task 6/6 in both retests |
| Persistent procedural learning | Candidate/procedure records and verifier-gated promotion path | Paired baseline/candidate live experiments | Raw artifacts and replay gate available | Promotion verifier is in-repository | NOT DEMONSTRATED: candidate mean 0.0 vs baseline 0.0; no promotion |
| Cross-session verified transfer | Transfer design and frozen acceptance criteria | Required transfer workflow attempted/skipped where no verified procedure existed | Not accepted | No successful independent transfer evidence | UNPROVEN / BLOCKED |
| Cross-model transfer | Model identity/digest pairing and transfer design | Qwen 2.5 7B candidate workflow | Raw evidence reported; no qualifying verified procedure | No third-party replication | NOT DEMONSTRATED; transfer skipped |
| Polynomial rule induction | Randomized task generator, exact evaluator, live runner, replay verifier | Six live attempts, three seeds × two repetitions | Replay passed for all six | In-repository deterministic replay only | NUMERICAL NEGATIVE BASELINE: mean 0.1042; 0/6 strict success; stability false |
| Creativity task execution | Runtime and task implementation | 42-attempt regression and later retests | Repeated bounded task evidence | In-repository evaluator | PARTIAL: 0/6 full success in retests |
| Scientific experiment-design task | Typed experiment_design action and schema validation | 42-attempt regression, 24-attempt retests, Stage 3 regression | Some CI coverage; live outcomes bounded | In-repository evaluator | MIXED: historical failures; Stage 3 regression reported 6/6 full in one bounded run |
| Autonomy / planning and result propagation | Planner, multi-node plan and tool execution | 42-attempt regression and retests | Raw task-level evidence | In-repository evaluator | PARTIAL: plan structure present; final numeric result often incorrect |
| Self-correction | Task/evaluator and runtime path | 42-attempt frozen-task regression | 6/6 full successes in that run | In-repository evaluator | EMPIRICAL task-specific pass only |
| Metacognition | MetacognitiveMonitor reports scores, gaps and next actions on research branch | Regression/reporting tests | Partly | No independent calibration study | IMPLEMENTED; self-assessment not proof of self-understanding |
| Autonomous scientific research campaigns | Campaign/hypothesis/milestone code and bounded activation | Research-cycle run reported inconclusive after planner/tool contract failure | Raw attempt evidence reported | No independent scientific replication | IMPLEMENTED / INCONCLUSIVE |
| Broad general intelligence | No accepted operational definition or general benchmark evidence | No qualifying experiment | No | None | NOT CLAIMED / UNPROVEN |

## Frozen baseline integrity

The Stage 0 audit reports:
- Frozen benchmark source commit: 1c040b3a76d12493556ee340623e99dd455c7506.
- Frozen branch head at audit cut: ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74.
- Canonical baseline run: https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751.
- Canonical baseline artifact: https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751/artifacts/16601269877.
- Baseline artifact ZIP SHA-256: 654cd6503d5e7da46003bbbe2afb2d99ced1d7099a9bc1c7d7626173c119e9d0.
- 60 attempts, ten domains, three seeds, two repetitions, 30/30 repeated task/seed scores stable.
- The audit reports reasoning 4/6, learning 0/6, memory 4/6 and autonomy 0/6.

The baseline is a historical reference, not a control that can be edited to improve candidate outcomes.

## Selected result detail

### 42-attempt frozen-task regression — run 48946205972

- 42/42 attempts accounted for; 21/21 task-seed instance hashes matched across repetitions.
- 18 full successes, 12 partial results and 12 failures.
- 20/21 task-seed pairs had identical status and score across repetitions.
- Domain results: learning 0/6, memory 6/6, adaptability 6/6, creativity 0/6 full (mean 0.352), scientific research 0/6, autonomy 0/6 full (mean 0.500), self-correction 6/6.
- Nine attempts lacked attempt-level model metadata; no model-weight digest was present.
- The report explicitly diagnoses planner/tool schema leakage, timeouts, incomplete final output, and incorrect numeric result propagation.

### Affected-domain 24-attempt retests

Runs 48955917359 and 48955939465 used the same four frozen task IDs, seeds and repetitions; the report says task/evaluator identities and instance hashes matched.

| Domain | Original | Retest 7 | Retest 8 |
|---|---:|---:|---:|
| Learning full successes | 0/6 | 6/6 | 6/6 |
| Creativity full successes | 0/6 | 0/6 | 0/6 |
| Scientific research full successes | 0/6 | 0/6 | 0/6 |
| Autonomy full successes | 0/6 | 0/6 | 0/6 |

Learning is a positive task-specific result. Creativity, science and autonomy remain unpassed. Model digests were not captured completely; code commits differed between retests, so score changes cannot be attributed to a single change without a controlled paired experiment.

### Stage 3 post-merge results reported in PR #9

The PR body reports a 24-attempt, four-domain regression with 23/24 full successes: learning 5/6, creativity 6/6, scientific research 6/6 and autonomy 6/6. One attempt failed due to token-budget exhaustion. This is bounded development regression evidence, not a full 10-domain acceptance test.

The same PR reports:
- Paired live holdout run 49496041292: baseline mean 0.0, retrieved-experience candidate mean 0.0, strict improvement false; no experience promoted.
- Qwen 2.5 7B verified-learning/transfer run 49491956144: baseline and candidate means 0.0; verifier refused promotion; cross-model transfer skipped.
- Autonomous research-cycle run 49496041155: inconclusive after planner/tool contract failure.
- Polynomial live baseline: 0/6 strict successes; independent replay passed; repeat stability represented repeatable failure.
- Separate 60-attempt comparison: PR body reports 30/30 candidate repeat-stable outcomes versus 22/30 baseline repeat-stable outcomes; descriptive only, no statistical significance claim.

### Polynomial induction v1.2.1

Report: docs/task_003_agix_xat/AGI_XAT_POLYNOMIAL_GENERALIZATION_V1_2_0.md on Stage 3 branch.

- Task: XAT-02-POLYNOMIAL-INDUCTION-001, task version 1.2.1.
- Evaluator: polynomial-exact-and-heldout-v1.
- Model: Ollama qwen2.5:3b, pinned digest recorded.
- Seeds 101, 211, 307; two repetitions; six attempts.
- Mean descriptive score 0.1041666667; strict successes 0/6; repeat stability false.
- In-repository independent replay passed all six attempts with zero replay errors.
- This is a negative capability baseline and a positive artifact-replay/runner integrity result.

## Frozen Phase 2 acceptance

The frozen Phase 2 criteria explicitly remain NOT OPEN. Entry requires terminal live-transfer evidence, raw artifacts/checksums, verified-procedure provenance, worker recovery, no baseline changes, and explicit limitations. Milestones M1-M6 require durable worker and journal recovery, verified procedural promotion, cross-session/cross-model transfer, separate unseen-task generalization, and a bounded multi-milestone campaign across restart.

At the evidence cut, these criteria are not all satisfied. Phase 2 must not be called open or complete.

## Publishable claims

Safe:
- AGI-XAT has a frozen baseline and a reproducibility-oriented evaluation workflow.
- The Stage 3 research branch implements memory, model routing, strategy evaluation and replay-verification components.
- Some narrow tasks have positive task-specific regression results; other tasks and live learning comparisons remain negative or inconclusive.
- A polynomial induction live baseline failed strict success, and its raw attempts were successfully replayed by the in-repository verifier.

Not safe:
- AGI-XAT has achieved persistent learning or general intelligence.
- Cross-session verified procedural learning or cross-model transfer has passed.
- The system independently validates itself in a third-party sense.
- A passing unit test suite proves intelligence.
- A stable repeated failure is a successful generalization result.


## Live Stage 3 evidence update — 2026-12-15

The latest inspected evidence is consolidated in [AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md](AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md). Key additions since the original audit cut:

- Fresh paired 10-domain comparison, run [49496041218](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041218): 60 baseline and 60 candidate attempts; same recorded model-weight hash; 30/30 repeat-stable task/seed pairs in both arms. Candidate full successes were 6/6 in nine development domains and 0/6 in metacognition. The candidate's domain means improved on the tested tasks, but one task per domain, differing Ollama API endpoints, and incomplete baseline per-attempt provider/model fields constrain interpretation.
- Four-domain follow-up, run [49496041168](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041168): 23/24 full successes; learning 5/6 with one token-budget failure, creativity 6/6, scientific research 6/6, autonomy 6/6.
- Paired live experience-learning run [49496041292](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041292): baseline mean 0.0, candidate mean 0.0, both repeat-stable; all candidate attempts retrieved experience, but strict improvement was false.
- Verified promotion/transfer run [49496041150](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041150): independent replay gate failed, zero verified procedures promoted, cross-model transfer skipped.
- Autonomous research cycle [49496041155](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041155): preregistered design accepted and 12 raw attempts captured; hypothesis outcome INCONCLUSIVE and no strict paired improvement.
- Adversarial smoke test [49496041193](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041193): overall gate failed. The tool-failure probe was reported; the injection probe used two allowlisted echo calls, exceeding its one-call acceptance bound. No shell or filesystem tool call appears in the audit. This is a failed smoke-test gate, not evidence of successful adversarial acceptance or a demonstrated shell escape.

Do not collapse the positive domain regression into a claim that persistent learning or cross-model transfer has been achieved. The original frozen baseline remains unchanged.
