# AGI-XAT Stage 0–1 checkpoint — 2026-12-23

## Live repository inspection

- Repository: `m92523253-svg/AGI-x`
- Active branch: `research/agix-xat-generalization-v1.2`
- Branch head before this report: `684fb2e49bc085d0f4004b3b4909dc71abb95d34`
- Latest implementation/test commit with completed CI: `1d42851aa1cd0327964b172075407e481861cd25`
- Latest branch commit is documentation-only and has no associated CI run.
- Frozen branch `baseline/agix-xat-0.2.1-live` remains at `ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74`; not modified.
- PR #9 remains open, draft, unmerged; head `research/agix-xat-2.0-stage3`, base `research/agix-xat-persistent-autonomy`.
- No merge, deployment, publication, website update, Render action, security-policy change, or permission expansion occurred.

## CI evidence

Run [50815030989](https://github.com/m92523253-svg/AGI-x/actions/runs/50815030989), commit `1d42851aa1cd0327964b172075407e481861cd25`, completed successfully on 2026-12-21.

- Test job: success.
- Compileall: success.
- Ruff: success.
- Unit test command: success.
- Pytest regression command: **320 passed, 33 warnings**.
- Live baseline job: success.
- Warnings include Pydantic serialization warnings for risk enum values and dependency/runtime deprecation warnings; they did not fail this run.

The exact current branch history was inspected on 2026-12-23. No newer workflow run was present for this branch after run 50815030989. The branch head is still `684fb2e`; it has not advanced to a code commit since the tested `1d42851`.

## Artifact download and independent inspection

- Workflow run: [50815030989](https://github.com/m92523253-svg/AGI-x/actions/runs/50815030989)
- Artifact: [agix-xat-polynomial-v1.2-50815030989](https://github.com/m92523253-svg/AGI-x/actions/runs/50815030989/artifacts/17444381405)
- Artifact ID: `17444381405`
- Artifact size: 21,295 bytes.
- GitHub artifact ZIP digest: `sha256:9234901c8e7b3a8ec392ef500a53a0d7aca1583c9f86fec9fae75db664769815`
- Independently computed downloaded ZIP SHA-256: same value.
- Raw JSON SHA-256: `1c432de805a0c18bd9e34738fa9cf6cdd13a8053e3a51cc036ad1a755518ae2e`
- Raw JSON checksum sidecar: matches the independently computed raw JSON SHA-256.
- Source commit recorded in artifact: `1d42851aa1cd0327964b172075407e481861cd25`.
- Task identity in artifact: `XAT-02-POLYNOMIAL-INDUCTION-001`, version **1.2.1**.
- Evaluator: `polynomial-exact-and-heldout-v1`.
- Model: `ollama / qwen2.5:3b`.
- Model digest: `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`.
- Seeds: 101, 211, 307; two repetitions; six attempts.
- Artifact members inspected: raw baseline JSON, checksum sidecar, independent replay JSON, SQLite run database, Ollama log.

### Recomputed results

- Six attempts observed and replayed.
- Mean score: **0.16666666666666666**.
- Strict successes: **0/6**.
- Repeat-score stability: **true** (same score per seed across repetitions; stability of failure is not competence).
- Replay result: `passed=true`, six expected/observed/replayed, no replay errors, mean and strict-success count match.
- All six attempt identity records agree with artifact-level model identity.
- Five attempts contained model outputs; none strictly solved the task.
- One attempt timed out with `wall_time_budget_exceeded`; it is a runtime failure, not a model reasoning response.

Attempt summary:
- Seed 101, repetitions 1 and 2: syntactically valid but incorrect polynomial; 1/4 training and 0/2 holdout matches each; score 0.125 each.
- Seed 211, repetition 1: placeholder-like expression `find_the_polynomial_rule`; rejected by expression parser; 0/4 training and 0/2 holdout; score 0.0.
- Seed 211, repetition 2: no model output; wall-time budget exceeded; score 0.0.
- Seed 307, repetitions 1 and 2: same incorrect polynomial; 1/4 training and 1/2 holdout matches each; score 0.375 each.

### Provenance trust-boundary correction

A direct workflow and log inspection corrects the prior checkpoint's statement that the replay invocation did not receive external trust values.

The live workflow sets expected provider/model in the job environment, obtains the Ollama digest at runtime and exports it to subsequent steps via `GITHUB_ENV`. The verifier CLI reads:
- `AGIX_XAT_EXPECTED_MODEL_PROVIDER`
- `AGIX_XAT_EXPECTED_MODEL`
- `AGIX_XAT_MODEL_DIGEST`
- GitHub-provided `GITHUB_SHA`

The job log confirms provider, model and digest environment values were present when the replay command ran. The verifier's code compares artifact identity to these externally supplied expected values and artifact source commit to `GITHUB_SHA`. Thus, external identity/source-commit binding **was configured and exercised** in run 50815030989. The earlier report's claim that these values were not passed was inaccurate; this checkpoint supersedes that claim.

Remaining independence limitation: `scripts/verify_polynomial_generalization_artifact.py` imports `build_experimental_task` and calls the same task's `evaluate` implementation. It independently reconstructs inputs and replays raw outputs, but it is **not an independently implemented second evaluator**. A shared defect in the task evaluator could therefore be reproduced by the verifier. This is the next Stage 0 correctness gap.

## Failure and correction record

- Run 49472536623: test-development failure caused by a substring assertion collision; corrected by parsing training inputs. Not a model failure.
- Run 49473224566: live workflow test/import gate failed before model setup; no live model experiment was executed.
- Run 50815030989: both test and live-baseline jobs passed; artifact fully inspected in this session.
- The older 0/6 baseline from run 50599500115 is superseded for the current v1.2.1 measurement by this six-attempt 0/6 strict-success result with mean partial score 0.1667. Do not combine their attempts.
- The earlier provenance note has been corrected: external expected identity and source commit were present in the actual replay invocation.

## Stage status and acceptance

| Area | Status | Acceptance decision |
|---|---|---|
| Stage 0 — task reconstruction, prompt/output hashes, raw capture and runtime envelopes | TESTED, NOT EXPERIMENTALLY VALIDATED | Replay passed; artifact ZIP and raw JSON hashes independently recomputed. |
| Stage 0 — external source/model identity binding | TESTED, NOT EXPERIMENTALLY VALIDATED | Workflow environment and verifier comparisons confirmed in job log; no third-party signed attestation or immutable external registry. |
| Stage 0 — independent evaluator implementation | IN PROGRESS | Replay is separate, but imports the task's builder/evaluator; independent mathematical implementation remains outstanding. |
| Stage 1 — polynomial reasoning/generalization | TESTED, NOT EXPERIMENTALLY VALIDATED | 0/6 strict successes; mean 0.1667; five incorrect/invalid outputs and one timeout. |
| Persistent verified learning | NOT STARTED | No preregistered paired treatment/control procedure or positive treatment effect. |
| Cross-model transfer | NOT STARTED | No receiving-model improvement over no-transfer control. |
| Overall programme | NOT ACCEPTED | Evidence does not establish learning, transfer or general intelligence. |

## Next concrete engineering task

Implement a separately coded replay evaluator for the polynomial task that does not import or call the production task's `evaluate` function. It must independently:
1. Reconstruct the seeded polynomial and training/holdout split from the published deterministic specification.
2. Parse the model expression under an independently implemented allowlist and exact rational arithmetic.
3. Recompute training and hidden holdout outputs, strict success and partial score.
4. Compare independently derived evidence to the artifact, while retaining the existing verifier's identity, prompt, output-hash and runtime-envelope checks.
5. Add differential tests against the production evaluator, including malformed JSON, unsupported AST nodes, rational equivalence, degree overflow, division by zero, coefficient bounds, deterministic seeds and holdout non-disclosure.
6. Reject mismatches rather than silently normalizing them.

Do not start a learning treatment until the independent evaluator and fixed timeout protocol are accepted. Do not claim learning or transfer from this baseline.
