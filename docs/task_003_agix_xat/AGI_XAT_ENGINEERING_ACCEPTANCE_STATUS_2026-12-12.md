# AGI-XAT engineering acceptance ledger — 2026-12-12

**Status:** active research branch; not a release certification.  
**PR:** https://github.com/m92523253-svg/AGI-x/pull/9  
**Branch:** `research/agix-xat-2.0-stage3`  
**Evidence cut:** commit `e869f0cc3e29101b1dd0ede936a18be1657d8293`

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

## E. Learning transfer and strategy promotion

Live unseen-task/model-transfer holdout:
- Workflow run: [48976663123](https://github.com/m92523253-svg/AGI-x/actions/runs/48976663123)
- Artifact: [16618760832](https://github.com/m92523253-svg/AGI-x/actions/runs/48976663123/artifacts/16618760832)
- Artifact ZIP SHA-256: `152fdbae5a06d13530c87d5921abff0dbf20f4d398a9c52894b7c264f4beac42`

The experiment paired two immutable model identities, `ollama/qwen2.5:3b` and `ollama/qwen2.5:1.5b`, over the same holdout prompts and task instances. Pairing and independent replay checks passed, but both models scored **0/18**. No verified procedural memory existed, so the cross-session memory-transfer task was not included. This does not demonstrate transfer.

A separate live strategy-promotion experiment [49007740817](https://github.com/m92523253-svg/AGI-x/actions/runs/49007740817) independently replayed six pairs, but baseline and candidate both scored 1.0. Promotion was correctly rejected because there was no strict improvement. No procedure was promoted. Its raw artifact is [16631555551](https://github.com/m92523253-svg/AGI-x/actions/runs/49007740817/artifacts/16631555551), ZIP SHA-256 `3aa028d1d5616685577c0753700c88e803697528cc69818283468c2c52139ce0`. The workflow previously skipped the cross-model holdout whenever promotion was rejected; this was a pipeline flaw, not evidence of transfer. Commit `f4665363db50a45e483772888e42b047dd9232b8` changes the workflow to run cross-model holdouts independently and explicitly report when no verified procedure exists. New run [49008536228](https://github.com/m92523253-svg/AGI-x/actions/runs/49008536228) was cancelled by a newer branch update before starting. A separate paired experience-learning holdout was added in commit `9e579adf3cfa1710fa535a6e54848ddc8b41ec23`; it compares no-memory and retrieved-experience arms over six unseen seeded instances using the same pinned live model and original evaluator. It seeds only an unverified lesson traced to the inspected historical failure artifact and cannot promote it to procedure. The workflow is [xat-live-experience-learning.yml](https://github.com/m92523253-svg/AGI-x/blob/research/agix-xat-2.0-stage3/.github/workflows/xat-live-experience-learning.yml); its run is queued/starting after commit `e869f0cc3e29101b1dd0ede936a18be1657d8293`.

A newer verified-learning/cross-model-transfer workflow is run [49005418665](https://github.com/m92523253-svg/AGI-x/actions/runs/49005418665); its result is pending at this evidence cut.

## F. Metacognition and autonomous research

The PR contains metacognitive reporting, confidence/uncertainty handling, capability-limit identification, research-design proposals, falsifiable experiment fields, bounded strategy tournaments and operator-gated campaign activation. Unit tests are part of the passing 94-test suite.

The first live autonomous-research attempt [49008243801](https://github.com/m92523253-svg/AGI-x/actions/runs/49008243801) failed before experiment execution because the script did not add the repository root to `sys.path` (`ModuleNotFoundError: agix_xat`). The script was repaired in commit `258c0cf5dabf4ef4dd70ed597e6a6ae336e6396c`; rerun [49008427976](https://github.com/m92523253-svg/AGI-x/actions/runs/49008427976) remains active at this evidence cut. Its design script still needs raw-artifact review before it can be accepted as a valid control-versus-treatment research experiment. This is implementation and test evidence, not yet a live demonstration that the system independently completes a research cycle, learns from the result, and improves on unseen tasks. Campaign activation remains an explicit operator action.

## G. Release disposition

- PR #9 remains draft and unmerged.
- The 0.2.1 baseline and its original artifact remain unchanged.
- The paired 60-versus-60 report is preserved as historical evidence; it is not relabelled as a current-head result.
- Raw artifacts are retained as GitHub Actions artifacts with their IDs and ZIP hashes recorded above.
- Do not claim general intelligence, verified learning transfer, broad adversarial safety or multi-host persistence.
- Hugging Face publication is not recorded as complete in this ledger.

## Remaining acceptance gates

1. Inspect the live autonomous research rerun [49008427976](https://github.com/m92523253-svg/AGI-x/actions/runs/49008427976) and its raw artifact; confirm whether its design truly compares a control and experience arm.
2. Inspect the paired live experience-learning holdout workflow and artifact; require six valid matched pairs, retrieved-memory IDs, same model digest, repeat stability and strict non-regressing improvement before accepting within-domain learning.
3. Inspect the latest cross-model holdout after the workflow change; distinguish ordinary model transfer from memory-based transfer and require a verified procedure for the latter.
4. Produce a current-head paired benchmark before making any claim that the current PR improves on the frozen 0.2.1 baseline.
5. Publish a release only after these gates are resolved or explicitly labelled as limitations.
5. Demonstrate within-domain, cross-domain and cross-model transfer on previously unseen holdouts with a verified procedural memory record.
6. Produce a current-head paired benchmark before making any claim that the current PR improves on the frozen 0.2.1 baseline.
7. Publish a release only after these gates are resolved or explicitly labelled as limitations.
