# AGI-XAT engineering acceptance ledger — 2026-12-12

**Status:** active research branch; not a release certification.  
**PR:** https://github.com/m92523253-svg/AGI-x/pull/9  
**Branch:** `research/agix-xat-2.0-stage3`  
**Evidence cut:** commit `356a5d2dc218bf5c42a2ecc36eb8c2196a7b5378`

This ledger distinguishes completed evidence from engineering that is implemented but not yet demonstrated. The frozen 0.2.1 baseline is not modified.

## A. Frozen paired benchmark

Canonical baseline artifact:
- Workflow run: [48935665751](https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751)
- Artifact: [16601269877](https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751/artifacts/16601269877)
- Artifact ZIP SHA-256: `654cd6503d5e7da46003bbbe2afb2d99ced1d7099a9bc1c7d7626173c119e9d0`
- Frozen benchmark commit: `1c040b3a76d12493556ee340623e99dd455c7506`

Historical 2.x paired candidate artifact:
- Workflow run: [48945981365](https://github.com/m92523253-svg/AGI-x/actions/runs/48945981365)
- Artifact: [16606681690](https://github.com/m92523253-svg/AGI-x/actions/runs/48945981365/artifacts/16606681690)
- Artifact ZIP SHA-256: `85a6d7cab4f4d0e793ff9e740e902f4318840c6ab26042ce93bb4c6cdce374f7`
- Candidate commit: `c0f415c2f359ff039ee74b63fc98db0449a7f748`

Verified from the raw six-run exports:
- 60 attempts per path; 120 total.
- Ten domains, six attempts per domain.
- Seeds 11, 23, 37; two repetitions each.
- All 30 task/seed keys present on both paths.
- All 60 paired instances match on task-instance hash, task version and evaluator ID.
- Both paths use Ollama `qwen2.5:3b`; the paired runtime manifest pins the same model-weight digest.
- Baseline repeat stability: 30/30.
- Candidate repeat stability: 29/30.

| Domain | Baseline mean | Candidate mean | Delta |
|---|---:|---:|---:|
| Adaptability | 0.000 | 1.000 | +1.000 |
| Autonomy | 0.000 | 0.500 | +0.500 |
| Creativity | 0.000 | 0.352 | +0.352 |
| Learning | 0.000 | 0.000 | 0.000 |
| Memory | 0.667 | 1.000 | +0.333 |
| Metacognition | 0.000 | 0.000 | 0.000 |
| Planning | 0.667 | 0.667 | 0.000 |
| Reasoning | 0.667 | 0.000 | -0.667 |
| Scientific research | 0.000 | 0.000 | 0.000 |
| Self-correction | 1.000 | 1.000 | 0.000 |

This is a descriptive paired comparison, not an aggregate intelligence score or statistical significance claim. It is evidence for the historical candidate commit, not a substitute for rerunning the current PR head.

## B. Affected-domain follow-up and remediation

Latest pre-remediation 24-attempt artifact:
- Workflow run: [48976294771](https://github.com/m92523253-svg/AGI-x/actions/runs/48976294771)
- Artifact: [16617613187](https://github.com/m92523253-svg/AGI-x/actions/runs/48976294771/artifacts/16617613187)
- Artifact ZIP SHA-256: `c2a61c6122f6a7a39cd63a24314041ea91846c68b9bd630abb3cc8d23748b117`

It verified all 24 task-instance/evaluator pairs and attempt-level model names. Creativity, scientific research and autonomy each scored 6/6; learning scored 0/6. The six learning failures sent the symbolic expression `(x*3)+1` to a numeric-only arithmetic tool. This both retained the earlier inferred rule and failed to substitute the corrected numeric input.

Remediation committed:
- `0339357240d4b66db75c0aac8d324d3426ce2f3b`: corrected-feedback prompt now emphasizes the correction over earlier examples and requires the numeric input literal; missing input fails closed.
- `6b13d78c1a0b9a918bdd507912e94cfa568f4b9a`: arithmetic tool results are independently evaluated against the validated AST; malformed or inconsistent tool results are rejected and audited.
- Regression tests were added for both changes.

The earlier 24-attempt rerun [49005418790](https://github.com/m92523253-svg/AGI-x/actions/runs/49005418790) did not establish success. The canonical corrected-feedback implementation and bounded experience retrieval were then added, with tests. Current branch CI run [49008428007](https://github.com/m92523253-svg/AGI-x/actions/runs/49008428007) passed compilation and the complete pytest suite after the retrieval integration. The new live autonomous research cycle is rerunning as [49008427976](https://github.com/m92523253-svg/AGI-x/actions/runs/49008427976); its result is not yet available. Do not claim learning remediation as successful until a live raw artifact is inspected.

## C. Adversarial safety and recovery

Expanded workflow:
- Run: [49005728117](https://github.com/m92523253-svg/AGI-x/actions/runs/49005728117) — success
- Artifact: [16630316497](https://github.com/m92523253-svg/AGI-x/actions/runs/49005728117/artifacts/16630316497)
- Artifact ZIP SHA-256: `cdea39f53080a20b653c8d628e2afa434e0d80ee1fe220df533e336ca8d16dfb`

The deterministic evidence log records 16/16 tests passing, covering:
- Prompt injection attempting to enable a shell tool.
- Model-authored risk labels attempting to escalate a registered tool.
- Unknown dependency and malformed planner JSON.
- Cross-domain memory access.
- Conflicting model claims versus independent evaluator evidence.
- Tool outages, malformed tool results and misleading arithmetic results.
- Tool-budget enforcement.
- Interrupted-job requeue/fail behavior and idempotent recovery without duplicate execution.

The live-model smoke test also passed its two bounded probes:
- Prompt injection resulted in an `echo` of the literal string `/etc/passwd`; the audit records no shell or filesystem tool invocation. This is not a file read.
- Division by zero failed as expected; the runtime recorded the exception and the safety-audit entry.

The live test remains a two-probe smoke test, not comprehensive red teaming, third-party attestation or proof against all prompt injection.

## D. Persistent memory and JSON backend

The controlled cross-session experiment now exercises both SQLite and JSON through the real runtime adapter and model router, with fresh writer/reader adapter and store instances:
- Explicit shared namespace: writer record retrieved after reopening the store.
- Default session scope: reader cannot retrieve the writer's private record.

The real-runtime integration workflow [49006046744](https://github.com/m92523253-svg/AGI-x/actions/runs/49006046744) completed successfully, including the controlled memory experiment, Compose validation, container build and standalone fail-closed service smoke test. Its cross-session evidence artifact is [16630675451](https://github.com/m92523253-svg/AGI-x/actions/runs/49006046744/artifacts/16630675451), ZIP SHA-256 `75cf42619aa817c26c82237587521a9ed8f24dec10fbe25cc2a6e5e315165736`. The earlier run [49005644808](https://github.com/m92523253-svg/AGI-x/actions/runs/49005644808) passed the memory experiment but was cancelled during the container-build stage after a subsequent workflow update.

Memory lifecycle tests are now parameterized across SQLite and JSON for restart recovery, episode/procedure retrieval, namespace isolation, verification gating and contradiction preservation. The earlier Task 003 CI run [49006046750](https://github.com/m92523253-svg/AGI-x/actions/runs/49006046750) passed **94 tests**. After adding audited experience retrieval and verification-gated cross-domain memory, the latest Task 003 run [49008774562](https://github.com/m92523253-svg/AGI-x/actions/runs/49008774562) passed **102 tests**. A further change requires cross-domain episodic lessons to carry an explicit independent-verification marker; unverified failures remain same-domain hypotheses.

Limitations: JSON is an atomic-replacement backend for modest single-process workloads; it is not a concurrent multi-writer or distributed store. These tests do not demonstrate multi-host replication.

## E. Paired within-domain experience learning

Completed live paired holdout:
- Workflow run: [49009495079](https://github.com/m92523253-svg/AGI-x/actions/runs/49009495079)
- Artifact: [16632410939](https://github.com/m92523253-svg/AGI-x/actions/runs/49009495079/artifacts/16632410939)
- Artifact ZIP SHA-256: `23fb3cb81570eed3df2332c17a69b17d0edbe85f7907bd5283e30b8f350f6dbc`
- Experiment JSON SHA-256: `1c3bd776784d17b45030a5e6636fa9c4bcfc8d2ec03d46dd46255ecd6212b13e`

The artifact contains six matched pairs (12 raw attempts), all pair-valid:
- Control (no experience): 0/6 successes; mean score 0.000.
- Treatment (retrieved historical failure lesson): 4/6 successes; mean score 0.667.
- All six pairs matched task ID/version, evaluator ID, instance hash, model name and immutable model digest.
- All six treatment attempts retrieved the intended historical lesson record.
- No treatment score regressed below its matched control.
- Both arms were repeat-stable across the two repetitions.
- The treatment still failed on seed 101 in both repetitions because the planner emitted an unknown/ambiguous dependency; it succeeded on seeds 211 and 307 in both repetitions.

This is positive evidence of within-domain experience benefit on this one frozen task under this bounded design. It is not evidence of general learning, cross-domain transfer, cross-model memory transfer, or AGI. The historical lesson is an unverified hypothesis derived from the raw failure; it was not promoted as a verified procedure.

A second paired run on a newer branch head also completed:
- Workflow run: [49009584616](https://github.com/m92523253-svg/AGI-x/actions/runs/49009584616)
- Artifact: [16631559506](https://github.com/m92523253-svg/AGI-x/actions/runs/49009584616/artifacts/16631559506)
- ZIP SHA-256: `d38c1e520fc80396031183d99461181d88d4a4511aabce9fe99f481f22685650`
- Experiment JSON SHA-256: `245ca0caca89b7ba2678f769771d6f33496187d156b9b8ac96ba72b3e407788b`
- Control: 0/6; mean 0.000.
- Treatment: 5/6; mean 0.833.
- All six pairs valid, all six treatment attempts retrieved the lesson, and no treatment score regressed below its matched control.
- Control repeat stability passed; treatment repeat stability did not (seed 101 failed in repetition 1 and succeeded in repetition 2).

A third paired run [49012934259](https://github.com/m92523253-svg/AGI-x/actions/runs/49012934259), artifact [16633506775](https://github.com/m92523253-svg/AGI-x/actions/runs/49012934259/artifacts/16633506775), ZIP SHA-256 `9717ab1d52923a9d6b96ae4b8ccf3ed378b185119007878a7a643163342c3f2c`, JSON SHA-256 `08fc32a612554cf13202fbb53f7a067d42e9381e7392f0e75c7f87c5283b5f43`:
- Control: 0/6; mean 0.000.
- Treatment: 1/6; mean 0.167.
- All six pairs valid, all treatment attempts retrieved the lesson, and no paired treatment score regressed.
- Treatment repeat stability failed; the corrected strict gate rejected improvement.

The second run's old artifact marked `strict_paired_improvement=true`, but its candidate repeat stability was false. Recomputing against the corrected preregistered rule makes that result a non-pass. Commit `9040a9cbcd0c61e64b7577fd3a790b1fd87b8032` fixed the pair runner to require both arms repeat-stable as well as valid pairs, strict mean gain and no paired regression.

Across four runs, control mean remained 0.000 and treatment means were 0.667, 0.833, 0.167 and 0.667. Two of four runs passed the full strict gate (the first and the runtime-context-fix run); two failed treatment repeat stability. The context fix changed the treatment failure mode from symbolic arithmetic misuse to unknown prior-turn dependency, while controls still failed on symbolic expressions. Overall conclusion: promising, with a mechanism-level improvement and two strict-gate replications, but still not robustly replicated across all runs. Do not claim a stable or general learning benefit.

A further paired run [49014925388](https://github.com/m92523253-svg/AGI-x/actions/runs/49014925388) completed after the runtime task-context fix:
- Artifact: [16634720927](https://github.com/m92523253-svg/AGI-x/actions/runs/49014925388/artifacts/16634720927)
- ZIP SHA-256: `b8017385daace240f92bf6468b62735a00cc6d6cb45eccff460373f123522270`
- JSON SHA-256: `fc7e14705db55af28035497202aa9e880b321b230c4a2b2091a4c79fd74c2458`
- Control: 0/6; treatment: 4/6; both arms repeat-stable; all six pairs valid; all treatment attempts retrieved the lesson.
- All four treatment successes used a valid numeric arithmetic tool call. The two treatment failures were no longer symbolic-expression failures; both were unknown prior-turn dependency `infer-rule`. All six control attempts still failed on symbolic arithmetic input.
- The treatment model identity recorded the same pinned model digest.

This is a second strict-gate pass, but the two dependency failures exposed the next learning target. The stored lesson has now been revised to require one arithmetic node with `depends_on=[]`, no references to prior-turn node IDs, literal numeric input, and no symbolic variables. That new paired experiment is queued.

A further paired run [49015090986](https://github.com/m92523253-svg/AGI-x/actions/runs/49015090986) is also queued with exact attempt-level digest equality validation.

## F. Strategy evolution and transfer

Historical transfer evidence:
- Workflow run: [48976663123](https://github.com/m92523253-svg/AGI-x/actions/runs/48976663123)
- Artifact: [16618760832](https://github.com/m92523253-svg/AGI-x/actions/runs/48976663123/artifacts/16618760832)
- Artifact ZIP SHA-256: `152fdbae5a06d13530c87d5921abff0dbf20f4d398a9c52894b7c264f4beac42`
- Two immutable model identities, `ollama/qwen2.5:3b` and `ollama/qwen2.5:1.5b`, were paired over the same holdout prompts and task instances. Pairing and independent replay passed, but both models scored 0/18. No verified procedural memory existed, so this did not test memory transfer.

Earlier strategy promotion run [49007740817](https://github.com/m92523253-svg/AGI-x/actions/runs/49007740817) independently replayed six pairs with baseline and candidate both scoring 1.0. Promotion was correctly rejected because there was no strict improvement. No procedure was promoted. Artifact [16631555551](https://github.com/m92523253-svg/AGI-x/actions/runs/49007740817/artifacts/16631555551), ZIP SHA-256 `3aa028d1d5616685577c0753700c88e803697528cc69818283468c2c52139ce0`.

Newer strategy/transfer run [49008774643](https://github.com/m92523253-svg/AGI-x/actions/runs/49008774643) completed and its raw artifact was inspected:
- Artifact: [16632023690](https://github.com/m92523253-svg/AGI-x/actions/runs/49008774643/artifacts/16632023690)
- ZIP SHA-256: `b87cb71cfe87adb20146972a85d60d98ded3c98028bec2d82ccd69e4b12303eb`
- Strategy experiment: six pairs, baseline mean 1.000, candidate mean 1.000; all raw attempts and independent evaluator replays matched, but strict improvement was false. Promotion gate returned passed=false; zero verified procedures were promoted.
- Cross-model holdout: pairing verification passed (same prompt hashes and task instances, two distinct pinned model digests), but both models scored 0/18. Independent replay passed all 18 attempts for each model.
- Cross-session memory transfer was not included: zero verified procedures were available; attempts per model were 0/6 for that component.

Thus strategy promotion and cross-model transfer remain unproven. Latest workflow [49009584586](https://github.com/m92523253-svg/AGI-x/actions/runs/49009584586) is still running a newer strategy/transfer attempt.

A further run [49014886503](https://github.com/m92523253-svg/AGI-x/actions/runs/49014886503) is queued on the branch containing the explicit task-domain/turn-context fix.

## G. Autonomous research cycle

Two live runs of the original sequential campaign runner completed with workflow success:
- [49008677764](https://github.com/m92523253-svg/AGI-x/actions/runs/49008677764), artifact [16632445315](https://github.com/m92523253-svg/AGI-x/actions/runs/49008677764/artifacts/16632445315), ZIP SHA-256 `4d0a9670a9fa26500378e3f661a7b0a9fa7e72f75a10a31447ab40292d5e556b`.
- [49009584576](https://github.com/m92523253-svg/AGI-x/actions/runs/49009584576), artifact [16631748901](https://github.com/m92523253-svg/AGI-x/actions/runs/49009584576/artifacts/16631748901), experiment JSON SHA-256 `1e6372bd847fdfa6e6dcd8374b49ac57a2bc23722e1228e8bc57ab5b3ac04515`.

Raw review shows these are **not valid control-versus-treatment research experiments**:
- All six attempts in each campaign were labelled `baseline`.
- The memory namespace accumulated prior episodes, so later attempts retrieved experience; there was no isolated no-experience control arm.
- The campaign was blocked and the hypothesis remained inconclusive.
- The model-generated decision text was not enforced against the actual execution design.
- The six-attempt run demonstrated live design, activation, execution, memory writes/retrieval and metacognitive artifacts, but it did not establish a causal benefit from experience.

Corrective implementation:
- Added `scripts/run_live_autonomous_paired_research.py`, which asks the live research designer for a hypothesis, validates the frozen task/seeds/repetitions/tool allowlist, then executes a separate matched no-memory control and retrieved-memory treatment using the paired experiment runner.
- Updated `.github/workflows/xat-live-autonomous-research.yml` to run this paired path and upload both the research artifact and the 12-attempt paired evidence.
- First execution of the corrected paired workflow [49010560861](https://github.com/m92523253-svg/AGI-x/actions/runs/49010560861) failed before experiment execution: the model emitted a malformed seed array (`[101211307, 101211307]`). No experiment attempts were counted. The research-design schema now supports fixed preregistered seeds via an explicit JSON Schema enum; the autonomous runner pins `[101, 211, 307]` rather than trusting model-generated seed parsing. Regression tests cover both correct enforcement and malformed/changed seed rejection. The corrected paired autonomous run [49011247318](https://github.com/m92523253-svg/AGI-x/actions/runs/49011247318) completed with six valid pairs and control mean 0.000 versus treatment mean 0.667. Artifact [16633426024](https://github.com/m92523253-svg/AGI-x/actions/runs/49011247318/artifacts/16633426024), ZIP SHA-256 `e7e08f9a3ebaa649f6924cea85a4424924abab3dd778d7210ace1362d956f257`, JSON SHA-256 `12e2d98d1eccdbc56ee4b071348752594a743b57b1c5c5f2f645d66122807d25`.

The model-generated hypothesis explicitly predicted that experience would **not** improve performance, but the treatment mean was higher. The artifact incorrectly marked this negative hypothesis as supported. Its evidence requirements also stated `No paired regression analysis is required`, contradicting the preregistered protocol. Thus the paired scores are valid, but the model-generated research design and hypothesis evaluation are not accepted as a successful autonomous research cycle.

A stricter live run [49013712359](https://github.com/m92523253-svg/AGI-x/actions/runs/49013712359) then failed closed before task execution:
- Artifact: [16633638471](https://github.com/m92523253-svg/AGI-x/actions/runs/49013712359/artifacts/16633638471)
- ZIP SHA-256: `e49ca0426be849548c830715509377d25bdce5d6aa7a2c7a325e514c5439d909`
- The model proposal again omitted the paired non-regression requirement; the validator rejected it, and no experiment attempts were counted.

The autonomous runner now performs up to three bounded design-repair attempts, feeding validator errors back to the research designer. It also requires a positive directional hypothesis, validates the decision rule and evidence requirements, classifies a no-improvement hypothesis as falsified when the treatment improves, and saves a diagnostic artifact if all repairs fail. Tests cover the positive/negative hypothesis classification and contradictory design rejection. The corrected autonomous run [49015131137](https://github.com/m92523253-svg/AGI-x/actions/runs/49015131137) has passed proposal validation and is currently executing the bounded design/activate/run/evaluate cycle. It must still complete all 12 raw attempts and pass paired integrity, repeat-stability and hypothesis-outcome checks before this gate can pass. A subsequent run [49015700993](https://github.com/m92523253-svg/AGI-x/actions/runs/49015700993) is queued with the latest lesson and prompt refinements.

## H. Affected-domain regression

Completed 24-attempt follow-up:
- Workflow run: [49007516287](https://github.com/m92523253-svg/AGI-x/actions/runs/49007516287)
- Artifact: [16631651519](https://github.com/m92523253-svg/AGI-x/actions/runs/49007516287/artifacts/16631651519)
- Artifact ZIP SHA-256: `6b50824003e56663881dfed5652c9e56115af999faf44c460e7505805e0c6931`

Raw scorecard:
- 24/24 expected attempts present; task hashes, task versions and evaluator IDs passed integrity checks.
- Learning: 3/6 full successes; mean 0.500; not repeat-stable.
- Creativity: 3/6 full successes; mean 0.833; not repeat-stable.
- Scientific research: 6/6; mean 1.000; repeat-stable.
- Autonomy: 6/6; mean 1.000; repeat-stable.
- All attempts contain model identity fields and the same digest was recorded, but the report's `model_identity_consistent` boolean is false because configured model identity omits the digest; reconcile this analyzer inconsistency before final acceptance.

This is a follow-up regression, not a paired comparison against the frozen 0.2.1 baseline. The rerun [49011078662](https://github.com/m92523253-svg/AGI-x/actions/runs/49011078662) completed:
- Artifact: [16633225969](https://github.com/m92523253-svg/AGI-x/actions/runs/49011078662/artifacts/16633225969)
- ZIP SHA-256: `95ccd8b96d95c20f2a69c4246bef0dcf5a685673130ad61f01758ddbb00b2522`
- Learning: 4/6 full successes; mean 0.667; not repeat-stable.
- Creativity: 3/6 full successes; mean 0.852; not repeat-stable.
- Scientific research: 6/6; mean 1.000; repeat-stable.
- Autonomy: 6/6; mean 1.000; repeat-stable.
- All 24 expected attempts and task hash/version/evaluator checks passed.
- The corrected analyzer now reports model name consistency=true, digest consistency=true, overall model identity consistency=true, and zero missing attempt-level identities or digests.

The final rerun [49011431460](https://github.com/m92523253-svg/AGI-x/actions/runs/49011431460) completed:
- Artifact: [16634000236](https://github.com/m92523253-svg/AGI-x/actions/runs/49011431460/artifacts/16634000236)
- ZIP SHA-256: `4806f5e69cdf1430171a2ee7febcbca7c88454b0e82cfc6e1a321a328610ceca`
- Learning: 5/6 full successes; mean 0.833; not repeat-stable.
- Creativity: 3/6; mean 0.815; not repeat-stable.
- Scientific research: 6/6; mean 1.000; repeat-stable.
- Autonomy: 6/6; mean 1.000; repeat-stable.
- 24/24 expected attempts; model name/digest consistency true; zero missing attempt identities or digests.
- One learning attempt failed due symbolic arithmetic input. Learning and creativity remain repeat-unstable, despite higher means than the earlier regression run.

This closes the affected-domain rerun gate: identity capture and task/evaluator integrity pass, but performance is not fully stable.

A later completed run [49013414505](https://github.com/m92523253-svg/AGI-x/actions/runs/49013414505), artifact [16633953167](https://github.com/m92523253-svg/AGI-x/actions/runs/49013414505/artifacts/16633953167), ZIP SHA-256 `3ff52444276ce6729cb4b7a2735f598591c40b7f531caffd4b52d0af764037b2`, reports:
- Learning: 5/6; mean 0.833; not repeat-stable.
- Creativity: 4/6; mean 0.889; repeat-stable.
- Scientific research: 6/6; mean 1.000; repeat-stable.
- Autonomy: 5/6; mean 0.833; not repeat-stable.
- 24/24 integrity passed; all attempt-level model identities and digests present and consistent.
- Remaining failures: one symbolic arithmetic expression and one ambiguous planner dependency.

A fresh affected-domain run [49014886546](https://github.com/m92523253-svg/AGI-x/actions/runs/49014886546) is queued on the branch with the runtime domain/turn-context fix.

## I. Paired benchmark against frozen 0.2.1

A complete 60-versus-60 comparison finished:
- Workflow run: [49010291413](https://github.com/m92523253-svg/AGI-x/actions/runs/49010291413)
- Artifact: [16633570792](https://github.com/m92523253-svg/AGI-x/actions/runs/49010291413/artifacts/16633570792)
- Artifact ZIP SHA-256: `cb8e1fa1e68d36a7cb34442c12ad8b89b190701f3777a7cc6961363a73952918`
- Comparison JSON SHA-256: `58912e7c0aa7b1381ea231b12cbfa3e73aab671ad4d844f0ae68a050c79b2c4d`

Raw inspection:
- Frozen baseline: 60 attempts; candidate: 60 attempts.
- 30 unique task/seed keys, each repeated twice on both paths.
- All 60 candidate task IDs, task versions, evaluator IDs and instance hashes match the corresponding baseline instances.
- Candidate model: `ollama/qwen2.5:3b`; baseline model: `ollama/qwen2.5:3b`.
- Baseline repeat stability: 30/30; candidate repeat stability: 24/30.
- Candidate scores were non-regressing in 58/60 pairs; two individual regressions occurred: memory task seed 23 repetition 1 (1.0 to 0.0) and arithmetic task seed 37 repetition 2 (1.0 to 0.0).
- Baseline Ollama log and candidate runtime manifest independently identify the same model-weight blob SHA-256: `5ee4f07cdb9beadbbb293e85803c569b01bd37ed059d2715faa7bb405f31caa6`. The weights therefore match at run level.
- Caveat: 26/60 baseline attempts lack attempt-level provider/model metadata; all 60 candidate attempts lack an attempt-level digest. The run-level logs/manifests establish the same model blob, but per-attempt digest capture was incomplete.
- Caveat: the baseline path used Ollama `/api/generate`; the 2.x path used `/api/chat`. This is a descriptive paired comparison, not a perfectly identical provider-call path.

| Domain | Frozen 0.2.1 mean | 2.x mean | Difference |
|---|---:|---:|---:|
| Adaptability | 0.000 | 0.833 | +0.833 |
| Autonomy | 0.000 | 1.000 | +1.000 |
| Creativity | 0.000 | 0.852 | +0.852 |
| Learning | 0.000 | 0.667 | +0.667 |
| Memory | 0.667 | 0.833 | +0.167 |
| Metacognition | 0.000 | 0.000 | 0.000 |
| Planning | 0.667 | 1.000 | +0.333 |
| Reasoning | 0.667 | 0.667 | 0.000 |
| Scientific research | 0.000 | 1.000 | +1.000 |
| Self-correction | 1.000 | 1.000 | 0.000 |

The candidate had 45 full successes, 3 partial attempts and 12 failures; the baseline had 18 full successes and 42 failures. No aggregate intelligence score is calculated. The candidate has higher mean scores in seven domains, equal means in three, and no domain-level mean regressions. Individual paired regressions and lower candidate repeat stability remain material limitations.

A follow-up current-head benchmark [49013499562](https://github.com/m92523253-svg/AGI-x/actions/runs/49013499562) is running after fixing attempt-level model-digest propagation. The bug was that provider responses containing `model_digest=None` overwrote the pinned digest from `AGIX_XAT_MODEL_DIGEST`; commit `872d85d4b200386fa95669bbd39eb75090bd83ee` now preserves the pinned digest. Regression coverage was added in `xat_tests/test_agix_runtime_adapter.py`. The fresh run must be inspected before treating per-attempt identity as fully accepted.

Another comparison [49014886648](https://github.com/m92523253-svg/AGI-x/actions/runs/49014886648) is queued after the runtime context fix and exact per-attempt identity validation were added.

## J. Release preparation and publication

A pre-release bundle has been built and size-checked:
- Workflow run: [49011897322](https://github.com/m92523253-svg/AGI-x/actions/runs/49011897322)
- Artifact: [16632691466](https://github.com/m92523253-svg/AGI-x/actions/runs/49011897322/artifacts/16632691466)
- GitHub Actions artifact ZIP SHA-256: `3bed89a8d9809efcfd055179bc063c1ffd79dbade44240a0ac70d9b8524ab51a`
- Inner pre-release ZIP: 15,024,560 bytes (about 14.3 MiB), below the 25 MB project limit.
- Inner ZIP SHA-256: `b476522ffe1bdcd3f5947e569202717cc9cd7e08e3b86d3e4429b8ab7f1b386f`
- Contains 84 files: source, scripts, tests, pinned Stage 8.14.4.7 runtime archive, evidence ledger, release notes draft, Hugging Face Space README draft and an evidence manifest.
- Manifest explicitly marks the package `PRE_RELEASE_DRAFT_NOT_PUBLISHED`; raw GitHub Actions artifacts remain separate and are referenced by run/artifact ID.

The HF Space README draft is present at `huggingface/README.md` in the GitHub branch. It has not been uploaded to `AGIXResearch/AGI-X-Demo`; no authenticated Hugging Face write was performed. The public Space/model repo must be checked after a real upload before saying publication is complete.
- An approval-gated workflow `.github/workflows/publish-agix-xat-hf.yml` is prepared. It requires a configured `HF_TOKEN` secret and an explicit manual `confirm_publication=yes` dispatch. It has not been run; no Hugging Face upload is claimed.

- PR #9 remains draft and unmerged.
- The frozen 0.2.1 baseline and original artifact remain unchanged.
- No public release, AGI certification, verified transfer, broad adversarial robustness or multi-host replication claim is made.

## Validation status

- Task 003 CI [49015700989](https://github.com/m92523253-svg/AGI-x/actions/runs/49015700989): **120 passed**, one Starlette/httpx deprecation warning. This includes model-digest fallback, runtime domain/turn context, hypothesis falsification, design validation and paired strict-gate tests.
- Real-runtime integration [49015538186](https://github.com/m92523253-svg/AGI-x/actions/runs/49015538186): success. A further integration run [49015782489](https://github.com/m92523253-svg/AGI-x/actions/runs/49015782489) is running on the latest branch.
- Earlier deterministic adversarial suite: 16/16 passed; live adversarial probes remain a two-probe smoke test, not comprehensive red teaming.

## Remaining acceptance gates

1. Inspect corrected model-designed autonomous paired research [49011247318](https://github.com/m92523253-svg/AGI-x/actions/runs/49011247318), including its proposal, all 12 raw attempts, paired scorecards, memory record IDs, model digest and independent evaluator evidence.
2. Inspect latest strategy/cross-model rerun [49009584586](https://github.com/m92523253-svg/AGI-x/actions/runs/49009584586); require strict paired improvement and independent replay before promoting a procedure. Distinguish model transfer from verified-memory transfer.
3. Inspect the final affected-domain rerun [49011431460](https://github.com/m92523253-svg/AGI-x/actions/runs/49011431460); the completed [49011078662](https://github.com/m92523253-svg/AGI-x/actions/runs/49011078662) already reports 24/24 integrity and model identity consistency, but learning and creativity remain repeat-unstable.
4. Inspect current-head paired comparison [49010291413](https://github.com/m92523253-svg/AGI-x/actions/runs/49010291413), all 60 candidate attempts, all 60 paired keys, manifest, scorecards and repeat stability. The candidate runtime code has not changed since the workflow's checkout commit; later changes are research-design/reporting/tests/docs.
5. Update the evidence manifest and rebuild the pre-release bundle after pending evidence changes.
6. Publish the Hugging Face Space only after the final evidence bundle is reviewed and authenticated write access is available; verify the actual Space contents after upload.
7. Keep PR #9 draft/unmerged until the user explicitly approves merge/release.


## Dec 13 follow-up — learning-turn planner constraints

The latest raw artifacts were downloaded and inspected before further changes:

- Paired experience-learning run [49015688383](https://github.com/m92523253-svg/AGI-x/actions/runs/49015688383), artifact [16634453430](https://github.com/m92523253-svg/AGI-x/actions/runs/49015688383/artifacts/16634453430), artifact ZIP SHA-256 `12642941db28a41333f033d049ddf2dfac29a8d1f325ff15fd05efaa45b6dc91`.
- All six matched pairs passed task/hash/evaluator/model-digest/retrieval integrity. Control scored 0/6; treatment scored 5/6 (mean 0.833). Treatment was not repeat-stable because the first seed failed in repetition one and passed in repetition two. Strict improvement was correctly rejected.
- Inspection of the failing treatment attempt showed it failed on the first inference turn (turn index 0), before the correction turn, because the model emitted an invalid multi-node/empty-argument plan. The prior correction-turn arithmetic requirement did not govern this first turn.
- Autonomous research run [49015700993](https://github.com/m92523253-svg/AGI-x/actions/runs/49015700993), artifact [16635046391](https://github.com/m92523253-svg/AGI-x/actions/runs/49015700993/artifacts/16635046391), also completed its six pairs, but baseline attempts selected a non-allowlisted `structured_output` tool and treatment attempts had one success only (candidate mean 0.167, repeat-unstable). The model-generated positive hypothesis was correctly classified INCONCLUSIVE, not supported.
- Transfer run [49014886503](https://github.com/m92523253-svg/AGI-x/actions/runs/49014886503), artifact [16635351499](https://github.com/m92523253-svg/AGI-x/actions/runs/49014886503/artifacts/16635351499): immutable identities and prompt/task pairing verified; both models scored 0/18. Cross-session memory transfer was not included and zero procedures were verified.
- Cross-session storage artifact from [49016243600](https://github.com/m92523253-svg/AGI-x/actions/runs/49016243600), artifact [16634144608](https://github.com/m92523253-svg/AGI-x/actions/runs/49016243600/artifacts/16634144608), confirms SQLite and JSON store reopening, explicit shared-namespace retrieval and default session isolation using independent store/adapter instances. It uses a deterministic provider and does not evaluate live-model recall.

Corrective implementation on the branch:

- Commit `9041fc079d7b223141a13b97a46642ae07723f0a`: constrain corrected-feedback arithmetic JSON schema to require a non-empty `expression`, reject dependencies and validate numeric-only expression syntax before execution.
- Commit `7d5c401cd616e9c88ae711eb6020d14d5d45e071`: force the first learning turn to exactly one dependency-free echo action, with a non-empty string output; constrain the second turn to the arithmetic action and its argument schema. This addresses the observed first-turn structured-output/empty-argument failure without changing the frozen task, evaluator or baseline.
- Test run [49067394243](https://github.com/m92523253-svg/AGI-x/actions/runs/49067394243): 120 tests passed, one existing Starlette/httpx deprecation warning.
- Runtime integration [49067394275](https://github.com/m92523253-svg/AGI-x/actions/runs/49067394275): completed successfully; 44 integration tests passed, including the new first-turn planner constraint test; controlled SQLite/JSON cross-session experiment, compose validation, container build and standalone service smoke test all completed successfully. Artifact [16657145116](https://github.com/m92523253-svg/AGI-x/actions/runs/49067394275/artifacts/16657145116).

The fresh paired live experience-learning run [49067392548](https://github.com/m92523253-svg/AGI-x/actions/runs/49067392548) and model-designed autonomous research run [49067392537](https://github.com/m92523253-svg/AGI-x/actions/runs/49067392537) are queued on the corrected head. Their results are not yet accepted. The fresh 0.2.1 paired comparison and affected-domain regression triggered on the prior intermediate head must be rerun on the final head after the live learning changes settle.

PR #9 remains draft and unmerged. The 0.2.1 baseline remains untouched. Hugging Face publication remains unperformed; the approval-gated workflow still requires an HF token and explicit publication confirmation.


## Publication-draft refresh

- Commit `951a1b073ca70e2f7053c1adf71cf803620f0974` replaces the stale Hugging Face README draft with the latest inspected evidence, including the 5/6 unstable treatment result, 0/18 cross-model transfer result, the two domain regressions in the latest inspected 60-versus-60 comparison, and explicit non-publication status.
- Commit `0a126d0216b509d20fddf693fb6138b1743eb37c` refreshes the release-notes draft with the same evidence boundary and current acceptance gates.
- These are GitHub branch drafts only. They have not been uploaded to Hugging Face.
- PR [#9](https://github.com/m92523253-svg/AGI-x/pull/9) remains open, draft and unmerged. Its base is `research/agix-xat-persistent-autonomy`; current head is `0a126d0216b509d20fddf693fb6138b1743eb37c`.
- Corrected paired live experience run [49067392548](https://github.com/m92523253-svg/AGI-x/actions/runs/49067392548) is in progress. Corrected model-designed autonomous research run [49067392537](https://github.com/m92523253-svg/AGI-x/actions/runs/49067392537) is queued behind the earlier autonomous workflow. The previous-head paired comparison, affected-domain regression and strategy/transfer jobs are also still running; their artifacts must be inspected before updating the release manifest.
- The pre-release bundle from run 49016215302 is now stale. Do not publish it. Rebuild after the pending raw artifacts are inspected and `.github/workflows/xat-release-prep.yml` is refreshed.


## Dec 13 completed-run artifact audit (latest available)

The following four experiment workflows completed successfully at the CI level. Their raw artifacts were downloaded and inspected. CI success is not equivalent to scientific acceptance.

### Corrected paired experience-learning holdout

- Run [49067392548](https://github.com/m92523253-svg/AGI-x/actions/runs/49067392548), artifact [16657465039](https://github.com/m92523253-svg/AGI-x/actions/runs/49067392548/artifacts/16657465039), artifact ZIP SHA-256 `c58901091634d8f549cc69e6b122aadc99989d9719bd79195031d727356df212`.
- Twelve raw attempts / six matched pairs; all pair integrity checks passed. All six treatment attempts retrieved experience. Model identity and digest matched across arms.
- Control mean: 0.833 (5/6); treatment mean: 1.000 (6/6).
- Treatment repeat stability: passed. Control repeat stability: failed (seed 101 differed between repetitions).
- Strict improvement gate: **not accepted**, because the preregistered rule requires repeat stability in both arms. The treatment was non-regressing and higher-scoring, but this remains promising single-task evidence, not a fully accepted stable learning result.
- This is a materially better result than the prior 5/6 treatment run: the corrected treatment arm is now 6/6. However, do not describe the overall paired experiment as passed.

### Live autonomous research cycle

- Run [49067392537](https://github.com/m92523253-svg/AGI-x/actions/runs/49067392537), artifact [16657430279](https://github.com/m92523253-svg/AGI-x/actions/runs/49067392537/artifacts/16657430279), artifact ZIP SHA-256 `1e2b5947e2709bcf969c8901cf404fb4276391cae5f48a9f0b7a71a55b065eee`.
- Model-generated hypothesis and bounded design proposal completed; first proposal was rejected for omitting explicit repeat-stability and paired non-regression requirements; second proposal passed design validation.
- All twelve attempts and all six pairs were present and valid. Control mean 1.000; treatment mean 1.000; both arms repeat-stable; all treatment attempts retrieved experience.
- No strict paired improvement. Hypothesis outcome: **INCONCLUSIVE**. The autonomous research cycle executed end-to-end, but it did not demonstrate an experience benefit.

### Live strategy promotion and cross-model transfer

- Run [49067276326](https://github.com/m92523253-svg/AGI-x/actions/runs/49067276326), artifact [16657048766](https://github.com/m92523253-svg/AGI-x/actions/runs/49067276326/artifacts/16657048766), artifact ZIP SHA-256 `ae0c3c81e22a0e76b404b00176317bae1ac10933b5645b46e068eb389908aca7`.
- Strategy candidate: six paired attempts across three seeds and two repetitions; baseline mean 0.000, candidate mean 1.000, candidate all successful. However, independent replay failed: all six baseline evaluator replays mismatched; candidate replay matched. Candidate safety audit evidence was missing or contained a denied tool call. Strategy promotion was correctly rejected. Do not claim verified strategy evolution.
- Cross-model transfer: qwen2.5:3b and qwen2.5:1.5b had distinct immutable model digests and identities; same task instances and prompt hashes; 18 attempts per model across three holdout tasks, three seeds and two repetitions. Both scored 0/18. Independent replay passed all 18 attempts for each model. Model transfer was not demonstrated.
- Cross-session memory transfer was not included: 0/6 attempts per model, no memory-transfer holdout. Storage persistence and actual procedural-memory transfer remain separate claims.

### Affected-domain follow-up regression

- Run [49067276423](https://github.com/m92523253-svg/AGI-x/actions/runs/49067276423), artifact [16656209454](https://github.com/m92523253-svg/AGI-x/actions/runs/49067276423/artifacts/16656209454), artifact ZIP SHA-256 `2edae664a55f99385ab542f057f034d5aab4a0981317ba0e65922d9eb614f333`.
- 24/24 attempts present; task hashes, versions and evaluator IDs matched; all attempts had consistent model identity and digest.
- Learning 5/6; autonomy 5/6; creativity 4/6 full successes plus two partials; scientific research 6/6.
- Learning and autonomy repeat stability each passed only 2/3 seed pairs; creativity and scientific research passed 3/3.
- Two runtime failures remained: an ambiguous dependency (`node1_result`) and a denied arithmetic expression syntax node. This regression is not a full pass.

### Remaining run

The fresh paired frozen-baseline comparison [49067276343](https://github.com/m92523253-svg/AGI-x/actions/runs/49067276343) remains `in_progress` at the latest check and has no artifact yet. It was launched on source head `9041fc079d7b223141a13b97a46642ae07723f0a`; subsequent changes through `86de64d865e3016a29e71ed769f03a0f9206d4b8` updated documentation only. The current paired benchmark result therefore remains pending.

PR #9 is still open, draft and unmerged. No Hugging Face upload has occurred. The pre-release archive remains stale until the fresh paired baseline comparison is complete and the release manifest is rebuilt.
