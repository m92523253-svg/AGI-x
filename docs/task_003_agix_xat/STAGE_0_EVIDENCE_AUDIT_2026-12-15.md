# AGI-XAT Stage 0 — Evidence Integrity and Experimental Audit

**Evidence cut:** 2026-12-15  
**Audit status:** IN PROGRESS — historical evidence inspected; current-head reruns pending  
**Research PR:** https://github.com/m92523253-svg/AGI-x/pull/9  
**Research branch:** `research/agix-xat-2.0-stage3`  
**Research head at audit cut:** `13316c4dbe28efcd92106659c936ae18a38d4a5a`  
**Frozen benchmark:** AGI-XAT 0.2.1

This report separates implementation, execution, benchmark performance, repeatability, independent verification, and scientific qualification. It does not certify AGI-XAT as AGI.

## 1. Repository and baseline integrity

- Repository: https://github.com/m92523253-svg/AGI-x
- PR #9 is open, draft, and unmerged. Its base is `research/agix-xat-persistent-autonomy`.
- The frozen branch `baseline/agix-xat-0.2.1-live` exists.
- Frozen benchmark source commit: `1c040b3a76d12493556ee340623e99dd455c7506`.
- The baseline branch head at audit time is `ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74`. Comparing the frozen source commit with that branch head shows only two added baseline documentation files: `BASELINE_REPORT.md` and `MANIFEST.sha256`. No benchmark task, score, or raw result was changed by those additions.
- Canonical baseline run: [48935665751](https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751).
- Canonical baseline artifact: [16601269877](https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751/artifacts/16601269877).
- Baseline artifact ZIP SHA-256: `654cd6503d5e7da46003bbbe2afb2d99ced1d7099a9bc1c7d7626173c119e9d0`.
- Baseline: 60 attempts, ten domains, seeds 11/23/37, two repetitions, 30 repeated task/seed instances. All 30 repeated scores were stable.
- Core baseline scorecards: reasoning 4/6 (0.667), learning 0/6, memory 4/6 (0.667), autonomy 0/6. These are task/evaluator-specific outcomes, not intelligence measurements.

**Disposition:** historical baseline integrity is supported by the branch comparison and immutable artifact manifest. The baseline remains untouched.

## 2. Frozen-baseline comparison evidence

Latest inspected 60-versus-60 paired comparison available at this audit cut:

- Run: [49067276343](https://github.com/m92523253-svg/AGI-x/actions/runs/49067276343).
- Artifact: [16657636742](https://github.com/m92523253-svg/AGI-x/actions/runs/49067276343/artifacts/16657636742).
- Artifact ZIP SHA-256: `65f5e12490c42a0d569dae7b9a511b43d6aa44e7f42f20132c1937cf8d516c59`.
- Candidate source commit: `9041fc079d7b223141a13b97a46642ae07723f0a`.
- 60 baseline and 60 candidate attempts; 30 task/seed fingerprints; two repetitions; all 60 task/evaluator pairs included.
- Baseline repeat stability: 30/30. Candidate repeat stability: 24/30.
- The comparison explicitly reports descriptive scores only, not a statistical significance test and not an aggregate intelligence score.

| Domain | Frozen 0.2.1 mean | Candidate mean | Difference |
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

The candidate's domain means are non-regressing in this comparison, but the candidate is not repeat-stable. The comparison also records a provider API difference (`/api/generate` for baseline versus `/api/chat` for candidate). The run-level manifest records the same model-weight blob SHA-256, but the 60 candidate raw attempts in this artifact have missing attempt-level model digests. Consequently, this artifact is useful descriptive evidence but does not satisfy the strongest per-attempt provenance standard.

### 2.1 Six unstable candidate task/seed pairs

Raw records from the six candidate run exports in artifact 16657636742 show these six pairs changed score between repetitions:

| Task | Seed | Repetition 1 | Repetition 2 | Observed failure mode |
|---|---:|---|---|---|
| Arithmetic reasoning | 11 | 320, score 1.0 | `$result`, score 0.0 | Planner emitted a final echo of an unresolved result placeholder after an arithmetic action. |
| Arithmetic reasoning | 37 | 58, score 1.0 | 49, score 0.0 | Second run produced an incorrect numeric result and used echo actions instead of a verified arithmetic result. |
| Persistent memory | 23 | empty output, score 0.0 | `JNYJQV`, score 1.0 | Same retrieval task produced an empty final answer in one repetition and the correct retrieved value in the other. |
| Adaptability / cipher | 11 | `UEESC`, score 1.0 | `ZJJXH`, score 0.0 | Second run called the decoder but returned/echoed the original encoded string rather than the decoded result. |
| Creativity | 23 | score 0.556 | score 1.0 | Output structure and constraint satisfaction varied; one response did not satisfy the required numbered-step format. |
| Creativity | 37 | score 0.667 | score 0.889 | Output structure and exact constraint satisfaction varied across repetitions. |

The instability is distributed across reasoning, memory, adaptability, and creativity. It is not explained by a single learning subsystem defect.

### 2.2 Required reliability repairs

- Arithmetic: prevent unresolved result placeholders from being treated as final answers; validate tool-result dependencies and final-output provenance.
- Memory: verify that a successful memory-retrieval tool result is propagated into the final response; distinguish retrieval success from final answer success.
- Adaptability: require the final output to be the decoder result, not a repetition of the encoded input.
- Creativity: make the task's formatting contract explicit and validate numbered-step formatting without silently rewriting model content.
- Provenance: rerun the paired comparison on the current head with immutable model identity/digest recorded on every attempt.

Do not relax the evaluator or change the frozen baseline to make these failures disappear.

## 3. Experience-learning and independent promotion evidence

Latest inspected paired experience-learning run on the prior current head:

- Run: [49318438958](https://github.com/m92523253-svg/AGI-x/actions/runs/49318438958).
- Artifact: [16766609680](https://github.com/m92523253-svg/AGI-x/actions/runs/49318438958/artifacts/16766609680).
- Artifact ZIP SHA-256: `54a88b3803fda000245a900046ead740c1885fc4243aed995ee98fc4414aef79`.
- Experiment JSON SHA-256: `4ff282aaa5f4a976483844ef2452f8b6b9b7ef42bf1a77885e153bf63c07806c`.
- Six valid matched pairs; both arms repeat-stable.
- Control mean: 0.000. Treatment mean: 0.000.
- All six treatment attempts retrieved the intended unverified episodic lesson.
- All six treatment attempts completed both turns and returned the correct second-turn numeric answer (`59`).
- All six treatment attempts inferred the first-turn mapping incorrectly (e.g. `2x^2+x+1` or `2*x^2+1`) instead of a rule fitting all five examples. The frozen evaluator correctly scored all six treatment attempts zero.

The result demonstrates retrieval and execution continuity, but no measured learning improvement. It does not qualify the lesson as a verified procedure.

### 3.1 Independent promotion and transfer gate

- Run: [49318438983](https://github.com/m92523253-svg/AGI-x/actions/runs/49318438983).
- Artifact: [16768968923](https://github.com/m92523253-svg/AGI-x/actions/runs/49318438983/artifacts/16768968923).
- Artifact ZIP SHA-256: `da2b189cb4630d837a0ce3e96a3ffa0967cf1470d690e8d140d5150cc24bc29a`.
- Independent verifier: `AGI-XAT-IndependentRawReplayVerifier-v1`.
- Candidate replay score: 0.000; baseline replay score: 0.000.
- Candidate attempts did retrieve experience, but all six failed the frozen evaluator.
- Independent verification: failed.
- Verified procedures: 0.
- Promoted procedures: 0.
- Cross-model transfer step: skipped because no verified procedure was available.

This was a correct fail-closed outcome. Do not bypass or weaken the verifier.

### 3.2 Learning-method diagnosis

The previous abstract finite-difference lesson was present in all treatment prompts but did not cause the model to correctly derive the target rule. The model executed the correction turn but did not validate the first-turn candidate formula against all examples.

A new intervention has been committed to the research branch: the lesson now includes a worked finite-difference example using a different dataset, explicit first/second differences, coefficient calculation, substitution checks, and an instruction to recalculate the current task from scratch rather than copy the example. The frozen task/evaluator and baseline were not changed.

- Script commit: `ce276dd9c84cc76a32bc8a25ffa113fc16aef37e`.
- Test commit: `13316c4dbe28efcd92106659c936ae18a38d4a5a`.
- New test coverage checks that the worked example is present and its intermediate calculations are explicit.
- Live experience run [49453139708](https://github.com/m92523253-svg/AGI-x/actions/runs/49453139708) and promotion/transfer run [49453139882](https://github.com/m92523253-svg/AGI-x/actions/runs/49453139882) were triggered on the script change and were still running at this evidence cut. Their outcomes are not yet accepted.

Important benchmark limitation: the current generalization task uses the same first-turn example mapping for every seed; the seed changes the correction-turn input. Six attempts therefore do not represent six independently generated mapping problems. Preserve this task as a mechanism-level replication, then add a new versioned task with per-seed randomized mappings before making broader generalization claims.

## 4. Persistent memory evidence

Current-head real-runtime integration:

- Run: [49318452433](https://github.com/m92523253-svg/AGI-x/actions/runs/49318452433).
- Artifact: [16768447426](https://github.com/m92523253-svg/AGI-x/actions/runs/49318452433/artifacts/16768447426).
- The controlled experiment passed for both `SQLiteMemoryStore` and `JsonFileMemoryStore`.
- A fresh writer store/adapter and reader store/adapter retrieved a record through an explicitly shared namespace after reopening the store.
- Default session namespaces remained isolated; a reader in a different default namespace received no writer records.

Limitations recorded by the artifact:
- A deterministic provider controls planner outputs, so this isolates storage/runtime behavior and does not evaluate live-model recall quality.
- Shared namespace retrieval is explicit opt-in; default session scope remains isolated.
- SQLite is single-host durable storage, not distributed replication or multi-host consensus.
- JSON atomic replacement is for modest single-process workloads, not concurrent multi-writer/distributed storage.
- Writer and reader are separate store/adapter instances, not separate machines.

**Disposition:** persistence and namespace isolation are implemented and tested at the storage/runtime level. Live-model recall quality, distributed persistence, and cross-host recovery remain unproven.

## 5. Current-head CI and integration

On research head `0fdce2f4a071d48cc31bae516d3473bb2a6cd092`:

- Task 003 CI run [49318452593](https://github.com/m92523253-svg/AGI-x/actions/runs/49318452593): completed successfully.
- Real-runtime integration run [49318452433](https://github.com/m92523253-svg/AGI-x/actions/runs/49318452433): completed successfully.
- Verified learning/transfer run [49318438983](https://github.com/m92523253-svg/AGI-x/actions/runs/49318438983): failed at the independent promotion gate, as described above.

On the newer research head `13316c4dbe28efcd92106659c936ae18a38d4a5a`, Task 003 CI, real-runtime integration, and the new live experiment workflows were queued/in progress at this evidence cut. Their outcomes must be inspected before updating this report.

## 6. Stage 0 conclusions

| Question | Finding | Status |
|---|---|---|
| Is the frozen 0.2.1 reference preserved? | Baseline branch contains the frozen source plus baseline report/manifest additions only; original benchmark evidence remains separately hashed. | PASS |
| Are historical comparison results reproducible and inspectable? | Raw 60-attempt candidate exports and comparison JSON were downloaded and inspected. | PASS for inspected artifact |
| Is the latest candidate repeat-stable? | 24/30 repeated candidate task/seed scores matched, versus 30/30 baseline. | FAIL |
| Is experience retrieval working? | All six treatment attempts retrieved the intended episode. | PASS for retrieval |
| Did the latest treatment improve performance? | Both arms scored 0/6; treatment did not improve. | FAIL |
| Was a procedure independently verified and promoted? | No; zero procedures promoted. | FAIL / correctly rejected |
| Was cross-model memory transfer demonstrated? | No; transfer was skipped after promotion rejection. | NOT DEMONSTRATED |
| Does persistent storage survive store/adapter reopening? | Yes for SQLite and JSON under the controlled deterministic-provider test. | PASS, limited scope |
| Is live-model cross-session recall qualified? | Not tested by the deterministic storage experiment. | NOT TESTED |
| Is the current research head benchmarked against frozen 0.2.1? | Latest inspected 60-versus-60 run targets commit 9041fc..., not current head 13316c4... | BLOCKED / RERUN REQUIRED |

## 7. Immediate Stage 0 exit criteria

1. Inspect the worked-example live experience run [49453139708] at the raw-attempt level.
2. Inspect promotion and cross-model transfer run [49453139882]; require independent replay and a verified procedure before transfer is attempted.
3. Inspect current-head Task 003 CI and runtime integration results for commit `13316c4dbe28efcd92106659c936ae18a38d4a5a`.
4. Run a fresh 60-versus-60 frozen-baseline comparison and affected-domain regression on the current head, preserving the frozen 0.2.1 source and artifacts.
5. Require attempt-level immutable model identity/digest in every comparison record.
6. Diagnose and repair the six repeat-stability failures without changing the frozen task/evaluator.
7. Design and preregister a new versioned randomized generalization task whose mapping examples vary by seed; keep the existing 1.1.0 task as a historical mechanism-level test.
8. Update the evidence ledger, checksums, and reproducibility instructions.

**Stage 0 remains IN PROGRESS.** The evidence is sufficient to identify concrete engineering targets, but not to claim the candidate is repeat-stable, that general learning is established, or that cross-model memory transfer has been achieved.


## 8. Addendum — further findings and corrective work (2026-12-15)

### 8.1 Worked-example intervention did not improve the 3B result

A follow-up live run tested the expanded memory lesson containing a separate worked finite-difference example:

- Verified-learning/transfer run: [49453139882](https://github.com/m92523253-svg/AGI-x/actions/runs/49453139882).
- Artifact: [16839915983](https://github.com/m92523253-svg/AGI-x/actions/runs/49453139882/artifacts/16839915983).
- Artifact ZIP SHA-256: `18c981d79f99b64e4baa0149260a61c19c6f5b7eceb0ccf24878838b16ea0a67`.
- Six valid pairs; control mean 0.000; treatment mean 0.000; both arms repeat-stable.
- All six treatment attempts retrieved the worked-example lesson.
- All six correction-turn outputs were correct for their seeded inputs.
- All six first-turn mapping rules remained incorrect (the model produced variants such as `2x^2+x+1` and `2*x+1`).
- Independent verifier rejected all six candidate attempts; zero procedures promoted; cross-model transfer was skipped.

**Conclusion:** Adding a worked example did not resolve the qwen2.5:3b rule-inference failure. Do not continue expanding the prompt with more prose and call that learning. The next experiment separates model-capacity limits from retrieval effects.

A new workflow configuration now uses qwen2.5:7b as the learning model, while retaining qwen2.5:3b and qwen2.5:1.5b as separate transfer targets. This is a diagnostic model-capacity experiment, not evidence of transfer:

- Workflow run: [49453894999](https://github.com/m92523253-svg/AGI-x/actions/runs/49453894999).
- Learning model: qwen2.5:7b.
- Transfer targets: qwen2.5:3b and qwen2.5:1.5b.
- The workflow is still running; no outcome is claimed.

### 8.2 Autonomous research preregistration mismatch discovered

Inspection of live autonomous research artifact [16766976533](https://github.com/m92523253-svg/AGI-x/actions/runs/49314066510/artifacts/16766976533) revealed a mismatch that the earlier design validator failed to detect:

- Model-generated design proposal and preregistered protocol named task `XAT-02-FEEDBACK-001`.
- The paired runner actually executed `XAT-02-FEEDBACK-GENERALIZE-001`, task version `1.1.0`, evaluator `feedback-generalization-protocol-v2`.
- The proposal's required tool list was arithmetic-only.
- The actual two-turn task requires echo on the inference turn and arithmetic on the correction turn.
- The old acceptance logic checked pair count, pair validity, and experience retrieval, but did not prove that the executed task/version/evaluator/tool contract matched the preregistration.

The earlier artifact's result must therefore be treated as an invalidly aligned research design, not as a fully qualified autonomous research experiment. Its numerical outcome was inconclusive, and no learning benefit was demonstrated.

Corrective code has been committed to the research branch:

- `d7980f3fb4f30654b85f35c7065c6e7c6f61e6ac`: align the proposal with the actual experimental task and add raw-pair preregistration validation.
- `b4f88ce42e83f4abe19d3599a37d4526623ae251`: tests for task, tool, task-version, evaluator, model-digest, pair-completeness, and treatment-retrieval mismatches.
- `1bf23648c764e891257c19b19322882023d7ef94`: make the research-design proposer tool allowlist include both arithmetic and echo.

The validator now requires:
- Exact task ID `XAT-02-FEEDBACK-GENERALIZE-001`.
- Task version `1.1.0`.
- Evaluator `feedback-generalization-protocol-v2`.
- Exact seeds and repetition count.
- Both arithmetic and echo in the proposal tool allowlist.
- Six unique, complete repetition/seed pairs.
- Matching task/evaluator/seed/instance hashes in both arms.
- Attempt-level provider, model, and immutable digest.
- Consistent baseline/candidate model identity.
- Exactly one retrieved treatment experience per pair.

The research question now explicitly labels this as a narrow mechanism-level fixed-mapping task with seed-varied correction input, not six different mapping problems or broad generalization.

Task 003 CI on commit `1bf23648c764e891257c19b19322882023d7ef94` passed **151 tests**. A newer current-head run is still in progress.

### 8.3 Current-head baseline comparison queued

A fresh 60-versus-60 comparison was triggered after the Stage 0 changes:

- Run: [49454010195](https://github.com/m92523253-svg/AGI-x/actions/runs/49454010195).
- Candidate commit under test: `db69373b0dfcf3438bf7e8d8a73c287ffb0ce1c8`.
- The workflow verifies the frozen baseline commit, task catalog blob, pinned runtime archive, and original raw evidence manifest before executing the comparison.
- At this addendum's creation, the workflow is running; no candidate score or repeat-stability result is claimed.

### 8.4 Current Stage 0 disposition

The following are now established:

- The original 0.2.1 baseline is preserved.
- The 24/30 candidate repeat-stability result has six individually identified unstable task/seed pairs.
- The 3B experience retrieval path works, but two successive lesson-prompt interventions did not produce a correct first-turn inference.
- The independent promotion gate correctly refuses to promote the unverified procedure.
- Cross-model transfer remains unproven because no procedure passed promotion.
- Persistent SQLite/JSON store reopening is tested under a deterministic provider, but live-model recall is not qualified.
- The autonomous research preregistration validator had a real task/tool mismatch and has now been tightened with regression tests.
- A 7B learning-model experiment and a fresh current-head frozen-baseline comparison are in progress.

**Stage 0 remains IN PROGRESS.** Do not proceed to claims of qualified learning, verified procedures, or cross-model transfer until the current-head experiments and independent evidence checks pass.


### 8.5 Research-design proposer had a frozen-catalog-only schema

The first corrected autonomous research run [49453772008](https://github.com/m92523253-svg/AGI-x/actions/runs/49453772008) failed closed before executing the experiment. The model repeatedly proposed the frozen task ID `XAT-02-FEEDBACK-001`, so the exact-task validator rejected the design. This was not just model stubbornness: inspection of `agix_xat/research_design.py` showed that `RouterResearchDesignProposer` hard-coded `frozen_task_ids()` into its JSON schema. The experimental holdout ID was therefore not an allowed value, even though the prompt explicitly requested it.

Corrective implementation:
- `4752f33805207e9bd4f562c82fcf912f81215659`: added an explicit, validated `allowed_task_ids` argument to the research-design proposer. The default remains the frozen task catalog.
- `a9011a85dcefe3f578ade29aed2581b5215da1a4`: configured the paired autonomous research workflow to allow only `XAT-02-FEEDBACK-GENERALIZE-001`.
- `50ccef436bf6bb6404a20cd1beaf3d5dbcb2c939`: reject empty/duplicate task allowlists and document that the generic campaign builder remains restricted to the frozen benchmark catalog.
- `aeb0c5ba8c3a43ae35323280ede00140a747b7b2` and `2c746fdf1231c5e74586109ce5088b184a25dcce`: add tests for custom experimental task allowlists and invalid allowlist rejection.

This preserves the historical benchmark boundary while allowing a separate experimental runner to preregister its own task. The latest autonomous research workflow [49454508663](https://github.com/m92523253-svg/AGI-x/actions/runs/49454508663) was triggered with this correction and is pending/in progress. No result is claimed yet.

### 8.6 Promotion verification is now model-identity-driven

The previous promotion verifier hard-coded qwen2.5:3b in its explicit runtime-failure check and pinned the prior failure artifact/lesson wording. That would reject a legitimate qwen2.5:7b learning attempt or the current worked-example lesson before evaluating its actual evidence.

Corrective changes:
- `35ae81d67cd13839024eba3d4f82cd458fdfb977`: promotion verifier now validates runtime-failure provenance against the model identity recorded in the paired artifact, and checks the latest failure run/artifact/hash and the full six-attempt failure observation.
- `eee2cf738117e7e3e82eec00c6bb718066c91cdb`: the promoted procedure text is now the exact lesson that was presented to and independently evaluated on the candidate, rather than a separately hard-coded paraphrase.
- `a85c6a77fd2561c2fc626bd507fc65bf62089a3d`: promotion tests use consistent qwen2.5:7b model identity across attempt and turn metadata.

Task 003 CI on `a85c6a77fd2561c2fc626bd507fc65bf62089a3d` passed. The newest CI run for the subsequent research-design changes is still pending/in progress.

**Current execution state:** the latest 7B learning/transfer run [49454334879](https://github.com/m92523253-svg/AGI-x/actions/runs/49454334879) is installing Ollama; the frozen-baseline comparison [49454010195](https://github.com/m92523253-svg/AGI-x/actions/runs/49454010195) is executing the immutable 0.2.1 baseline; the newly corrected autonomous research run [49454508663](https://github.com/m92523253-svg/AGI-x/actions/runs/49454508663) is pending. All three remain unqualified until their raw artifacts are inspected.


### 8.7 Second 3B replication confirms the learning failure

A second live 3B experience-learning run on the expanded worked-example lesson completed:

- Run: [49453508514](https://github.com/m92523253-svg/AGI-x/actions/runs/49453508514).
- Artifact: [16838617522](https://github.com/m92523253-svg/AGI-x/actions/runs/49453508514/artifacts/16838617522).
- Artifact ZIP SHA-256: `9722043f8f7309c92aefeb4a266cb5d32c0193202515191388d0e61002ccb5ee`.
- Six valid pairs; control mean 0.000; treatment mean 0.000; both arms repeat-stable.
- All six treatment attempts retrieved the expanded lesson and answered the correction turn correctly.
- All six first-turn inferred rules were incorrect. The outputs varied between `2x^2+x+1` and `2*x+1`.
- No strict improvement; lesson remains unverified.

The associated promotion/transfer workflow [49453508577](https://github.com/m92523253-svg/AGI-x/actions/runs/49453508577) produced artifact [16838918545](https://github.com/m92523253-svg/AGI-x/actions/runs/49453508577/artifacts/16838918545), ZIP SHA-256 `4181b7dc0e97125cd5c35909be59ac0892dc981e682837c5a7b8a7792a536595`. Independent replay scored all six candidate attempts 0.000, rejected the candidate, and promoted no procedure. This is the expected fail-closed result.

### 8.8 Latest run set on research head

Research head at this addendum: `2d39b57c3c6b1185189fe488e49a064fbf616447`.

- Task 003 CI: [49454765807](https://github.com/m92523253-svg/AGI-x/actions/runs/49454765807) — in progress at the time of this update.
- 3B paired experience replication: [49454765776](https://github.com/m92523253-svg/AGI-x/actions/runs/49454765776) — in progress.
- 7B learning with 3B/1.5B transfer targets: [49454765843](https://github.com/m92523253-svg/AGI-x/actions/runs/49454765843) — in progress with the updated promotion verifier and latest failure provenance.
- Autonomous research cycle with explicit experimental-task allowlist: [49454765777](https://github.com/m92523253-svg/AGI-x/actions/runs/49454765777) — pending.
- Frozen 0.2.1 paired comparison [49454010195](https://github.com/m92523253-svg/AGI-x/actions/runs/49454010195) — still executing the immutable baseline phase.

No result is claimed for any run still pending or in progress.


### 8.9 Latest engineering regression suite

Task 003 CI on research commit `2d39b57c3c6b1185189fe488e49a064fbf616447` completed successfully:

- Run: [49454765807](https://github.com/m92523253-svg/AGI-x/actions/runs/49454765807).
- Result: **156 tests passed**, one warning.
- This validates the code/test changes through the model-independent promotion verifier, explicit research task allowlists, and the latest evidence metadata. It does not qualify the live learning hypothesis or replace the pending live experiments.


### 8.10 Current runtime contains targeted guards for the six older instability modes

Code inspection confirms that the candidate runtime in comparison commit `db69373b0dfcf3438bf7e8d8a73c287ffb0ce1c8` includes deterministic protocol constraints absent from the older comparison commit `9041fc079d7b223141a13b97a46642ae07723f0a`:

- Arithmetic benchmark tasks are constrained to exactly one dependency-free arithmetic node with a numeric expression.
- Caesar-cipher tasks are constrained to exactly one dependency-free `caesar_decode` node with canonical text/shift arguments.
- Memory store/retrieve tasks are routed through their registered deterministic tools with canonical key/value arguments.
- Creativity output aggregation normalizes inline numbered separators into separate lines while preserving model-generated words.
- Runtime evidence retains sanitized plan traces and output-node provenance.

The current runtime adapter blob is `664b542facdb5c98b02e4e8c67398f0a38b7c875`; the older 9041 comparison used `bf0ce3b02415830242b1ae20fe9d797ba6609a90`. Existing regression coverage includes `xat_tests/test_agix_runtime_adapter.py` and `tests/test_xat_v2_runtime_sanitizer.py`.

These are implemented guards, not proof that the six old failure modes are eliminated. The 60-versus-60 current candidate comparison [49454010195](https://github.com/m92523253-svg/AGI-x/actions/runs/49454010195) must confirm their effect through raw repeat-level evidence.


### 8.11 Third 3B replication remains 0/6

The latest 3B run on research head `2d39b57c3c6b1185189fe488e49a064fbf616447` completed:

- Run: [49454765776](https://github.com/m92523253-svg/AGI-x/actions/runs/49454765776).
- Artifact: [16840221598](https://github.com/m92523253-svg/AGI-x/actions/runs/49454765776/artifacts/16840221598).
- Artifact ZIP SHA-256: `2509c7af4c1db55f1c5c164f159ab29b9fde73ef63da92a963b30fe2136610e6`.
- Six valid pairs; both arms repeat-stable; baseline mean 0.000; treatment mean 0.000.
- All six treatment attempts retrieved the procedure and answered the correction turn correctly, but all six first-turn rules remained incorrect.
- Model identity: `ollama/qwen2.5:3b@357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`.

This is a third reproducible 3B failure of the same narrow inference task. Stop treating more prompt paraphrasing on qwen2.5:3b as the primary fix. The active next experiment is qwen2.5:7b learning followed by fresh-session transfer attempts on qwen2.5:3b and qwen2.5:1.5b.


### 8.12 Generalization task evaluator is fixed-instance and token-based

Inspection of `agix_xat/experimental_tasks.py` confirms a second benchmark-design limitation:

- The first-turn examples `1->5, 2->8, 3->11` (in the transfer task) and the quadratic mapping examples in `XAT-02-FEEDBACK-GENERALIZE-001` are fixed across seeds.
- For `XAT-02-FEEDBACK-GENERALIZE-001`, seeds vary the correction-turn numeric input, not the mapping examples.
- The first-turn correctness check for the quadratic task checks for tokens expressing “square” and “add three”; it does not parse a proposed expression and verify mathematical equivalence against every example.
- Therefore the current 1.1.0 task is a narrow fixed-instance protocol test. It is not a valid general-purpose measure of polynomial induction or broad generalization.

Preserve version 1.1.0 unchanged as a historical mechanism-level test. Before claiming generalization, create a new versioned task (proposed 1.2.0) with:
1. Per-seed generated mapping examples and hidden coefficients.
2. A preregistered family of supported functions and input ranges.
3. A symbolic or deterministic evaluator that parses the candidate rule and checks it against every supplied example, including equivalent algebraic forms.
4. A held-out input not present in the examples.
5. A no-memory control, verified-procedure treatment, irrelevant-memory control, and fresh-session condition.
6. A task-instance hash and evaluator-version hash in every attempt.

The evaluator must verify the candidate rule mathematically; it must not accept a rule merely because it contains expected words.
