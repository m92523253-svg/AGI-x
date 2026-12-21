# AGI-XAT Stage 0–1 checkpoint — 2026-12-20

## Repository state

- Repository: `m92523253-svg/AGI-x`
- Active branch: `research/agix-xat-generalization-v1.2`
- Head commit: `f74878e2759fa4b5b120788753993d107a7dc38d`
- Frozen baseline: `baseline/agix-xat-0.2.1-live` — not modified.
- Existing PR #9 remains draft and unmerged.
- No deployment, publication, merge, website, or Render actions were performed.

## Work completed in this checkpoint

Commit `f74878e2759fa4b5b120788753993d107a7dc38d` adds adversarial replay tests in `tests/test_agix_xat_generalization_v1_2.py` for:
- tampered task-instance hash;
- tampered prompt checksum and substituted prompt;
- substituted raw model output;
- attempt-level model digest mismatch;
- duplicate and missing preregistered attempts;
- malformed JSON handled by the verifier CLI without an uncaught crash.

The preceding commits on this branch are:
- `cc6886181561dd22607af40ea76696e9b71dc94c` — external model/source provenance pinning.
- `e50caa40f34e92378cbefe8d824cacaf49d8f59f` — deterministic Friday fixture for the FINRA weekend test.

## CI verification

GitHub Actions run [50599500115](https://github.com/m92523253-svg/AGI-x/actions/runs/50599500115), run number 1248, completed successfully on commit `f74878e2759fa4b5b120788753993d107a7dc38d`.

- Repository-wide pytest command: **315 passed, 0 failed**, 33 warnings, 15.86 seconds.
- Ruff static analysis: passed.
- Python compilation: passed.
- Separate unittest regression group: 9 passed.
- Live polynomial baseline job: completed successfully.
- Warnings include Starlette/FastAPI deprecations, Pydantic serializer warnings, and GitHub Actions Node.js deprecation notices; they did not fail this run.

## Live no-memory baseline

Run: [50599500115](https://github.com/m92523253-svg/AGI-x/actions/runs/50599500115)  
Artifact: [agix-xat-polynomial-v1.2-50599500115](https://github.com/m92523253-svg/AGI-x/actions/runs/50599500115/artifacts/17355558265)  
Artifact ID: `17355558265`  
Artifact ZIP SHA-256: `4ce817a05192c7ed42518aca3f44b5c3ce58264c251c4d9bf5ce59e18ded0346`  
Raw baseline JSON SHA-256: `b2b1fc1c9bd89c330098f7afe1d923ecb9eb2605f7169708af52ab979a6eb34a`  
Source commit recorded in artifact: `f74878e2759fa4b5b120788753993d107a7dc38d`

Runtime identity:
- Provider/model: `ollama / qwen2.5:3b`
- Model digest: `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`
- Memory read budget: zero; recorded retrieval evidence says memory disabled / zero read budget.
- Task/evaluator: `XAT-02-POLYNOMIAL-INDUCTION-001`, version `1.2.1`, evaluator `polynomial-exact-and-heldout-v1`.
- Seeds: 101, 211, 307; two repetitions; six attempts.

Results:
- Mean score: **0.000**.
- Strict successes: **0/6**.
- All six attempt identities and seed/task pairings validated.
- Score repeat-stability flag: true, but this only means repeated scores were equal; because all scores were zero it is not evidence of competence or learning.
- Three attempts returned expressions that failed exact training/holdout evaluation.
- Three attempts timed out before a model response (`wall_time_budget_exceeded`); these are runtime/time-budget failures, not reasoning outputs.
- Per-seed repeated scores were all 0.0.

Independent replay output recorded:
- `passed: true`
- 6 expected / 6 observed / 6 replayed attempts
- replayed mean 0.0; strict successes 0; no replay errors.

The artifact ZIP was downloaded and inspected. It contains the raw JSON, its SHA-256 sidecar, independent replay JSON, SQLite run database, and Ollama log. The raw JSON's embedded SHA-256 sidecar matches the independently computed hash. The ZIP digest matches the GitHub Actions artifact digest.

## Evidence interpretation and limitations

- The CI result establishes that the checks actually executed in this workflow pass; it does not establish reasoning competence.
- This is a clean no-memory baseline, not a treatment/control learning experiment.
- The live run demonstrates the runner, model pinning, evidence capture, and current independent replay procedure operated end-to-end. It does **not** demonstrate successful polynomial induction, learning, transfer, or general intelligence.
- Independent replay recomputes evaluator scores from recorded raw outputs and reconstructs seeded tasks/prompts. It still cannot prove that an artifact has not been replaced by an actor able to rewrite all contents and hashes. A trusted external signature or immutable digest registry is still needed for that stronger threat model.
- Three timeouts materially confound the reasoning score. A subsequent run should separate model-response failure from infrastructure/runtime timeout and tune the wall-time budget only through a documented, fixed protocol.
- The existing task documentation filename ends in `V1_2_0`, while the actual task and runner identify version `1.2.1`. Keep the actual runtime identity as 1.2.1; a future cleanup should align the filename and references without rewriting historical evidence.

## Stage status

| Stage / criterion | Status | Acceptance decision |
|---|---|---|
| Stage 0 — deterministic task identity, provenance pinning, raw capture, independent score replay | TESTED, NOT EXPERIMENTALLY VALIDATED | Replay passes; stronger external attestation remains open. |
| Stage 0 — adversarial replay rejection tests | TESTED, NOT EXPERIMENTALLY VALIDATED | New tampering cases are covered by passing CI; coordinated artifact replacement remains outside current trust boundary. |
| Stage 1 — polynomial reasoning/generalization baseline | TESTED, NOT EXPERIMENTALLY VALIDATED | 0/6 strict success; no capability acceptance. |
| Stage 1 — persistent learning | NOT STARTED | No verified paired treatment/control procedure on this task yet. |
| Stage 1 — cross-model transfer | NOT STARTED | No receiving-model transfer experiment. |

**Overall acceptance: NOT ACCEPTED.** Preserve the negative baseline and timeout evidence as-is.

## Next concrete engineering tasks

1. Add external artifact integrity verification: independently compare the downloaded artifact ZIP digest against GitHub's artifact metadata and preserve that receipt with the run record; evaluate signed provenance/attestation without assuming unsigned commit metadata is trusted.
2. Inspect and test the runner's timeout handling and per-attempt wall-time budget. Keep timeout failures explicitly distinct from model reasoning failures.
3. Expand deterministic evaluator tests for rational equivalence, unsupported AST syntax, degree overflow, division by zero, coefficient bounds, seed determinism, and holdout leakage.
4. Only after the procedure is fixed and replayable, preregister a paired no-memory versus verified-experience experiment. Do not call memory retrieval learning.

## Follow-up repository audit — 2026-12-21

### Live repository state

- Active branch: `research/agix-xat-generalization-v1.2`
- Audited head before this report update: `9cd9345a2a1e76f1ace5957bb306cb76de353488`
- Frozen baseline branch head observed: `ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74`; no baseline writes were made.
- Open PR #9 remains unmerged and draft (head `5f4ecca6d8dda688847d062720028f77970f75f7`); no PR action was taken.
- The current experimental branch contains the independent verifier at `scripts/verify_polynomial_generalization_artifact.py` and expanded tests at `tests/test_agix_xat_generalization_v1_2.py`.
- The current branch tree does not contain a standalone `.github/workflows/xat-live-polynomial-generalization.yml`; the live baseline execution is integrated into the Task 003 workflow. No separate live-polynomial workflow was found in the current tree.

### Requested historical run checks

- Run [49473224540](https://github.com/m92523253-svg/AGI-x/actions/runs/49473224540): test job completed successfully. Its successful test gate does not imply the separate live baseline completed.
- Run [49473224566](https://github.com/m92523253-svg/AGI-x/actions/runs/49473224566): live-baseline job failed before installing/running Ollama or invoking the model. The failure was test collection/import, not a model reasoning failure: pytest imported the repository root package and raised `ModuleNotFoundError: No module named 'agix'` from root `__init__.py`. The artifact upload step found no raw baseline files, so this run produced no experiment artifact. This failure is preserved as an infrastructure/test-discovery failure and is superseded for baseline evidence by the later successful run below; it is not silently reclassified as a model failure.
- The relevant older live workflow did not run its model stage; therefore no score should be inferred from 49473224566.

### Latest verified experiment remains the 2026-12-20 baseline

Run [50599500115](https://github.com/m92523253-svg/AGI-x/actions/runs/50599500115) is the latest observed completed Task 003 run on this branch. It succeeded on `f74878e2759fa4b5b120788753993d107a7dc38d`, not on the current report-only head `9cd9345a2a1e76f1ace5957bb306cb76de353488`.

- Test suite: 315 passed, 0 failed; Ruff and Python compilation passed; separate unittest regression group 9 passed.
- Live no-memory baseline: six attempts, model `ollama/qwen2.5:3b`, digest `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`, seeds 101/211/307, two repetitions.
- Result: mean 0.000, strict success 0/6; three model responses were incorrect under exact training/holdout evaluation and three attempts timed out before a response. Repeat-score stability is true but all-zero stability is not competence.
- Artifact [17355558265](https://github.com/m92523253-svg/AGI-x/actions/runs/50599500115/artifacts/17355558265), ZIP SHA-256 `4ce817a05192c7ed42518aca3f44b5c3ce58264c251c4d9bf5ce59e18ded0346`; raw JSON SHA-256 `b2b1fc1c9bd89c330098f7afe1d923ecb9eb2605f7169708af52ab979a6eb34a`. Prior inspection recorded successful six-attempt independent replay.
- No workflow run was returned for the current report-only head `9cd9345a2a1e76f1ace5957bb306cb76de353488`; do not label that commit CI-verified.

### Acceptance decision and next task

- Stage 0: **TESTED, NOT EXPERIMENTALLY VALIDATED**. The recorded replay validates the six captured attempts; externally trusted signing/immutable digest attestation remains outstanding.
- Stage 1 reasoning/generalization: **TESTED, NOT EXPERIMENTALLY VALIDATED**. The only measured live result remains 0/6 strict successes, with runtime timeouts separated from incorrect model responses.
- Persistent learning and cross-model transfer: **NOT STARTED**. No suitable preregistered treatment/control procedure or receiving-model transfer evidence has been established.
- Overall: **NOT ACCEPTED**.

Next task: run the current branch's Task 003 CI on the exact head after this report update, then add focused tests for fractional rational equivalence and coefficient-bound enforcement in the independent evaluator. Only then consider a fixed-protocol rerun that separates response timeout from reasoning accuracy. Do not start a learning treatment until the no-memory protocol and verifier are accepted.

## Engineering follow-up — 2026-12-21

- Report audit commit: `159e2181038e4155fb48d19e98dbde88334f126c`.
- Added deterministic evaluator tests in commit `1d42851aa1cd0327964b172075407e481861cd25`:
  - exact fractional rational coefficients and algebraically equivalent forms;
  - numerator and denominator coefficient bit-bound rejection;
  - degree overflow after polynomial multiplication and acceptance of a simplified degree-2 expression.
- These are test additions only; the evaluator implementation and historical tasks were not changed.
- GitHub Actions run [50815030989](https://github.com/m92523253-svg/AGI-x/actions/runs/50815030989) was created for commit `1d42851aa1cd0327964b172075407e481861cd25`. At the end of this session it was **queued**; no pass/fail result is claimed.
- Current branch head at end of session: `1d42851aa1cd0327964b172075407e481861cd25`.
- Stage 0/1 acceptance remains unchanged: Stage 0 **TESTED, NOT EXPERIMENTALLY VALIDATED**; Stage 1 **TESTED, NOT EXPERIMENTALLY VALIDATED**; learning and transfer **NOT STARTED**; overall **NOT ACCEPTED**.
