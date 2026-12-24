# AGI-XAT 2.0 — 2026-12-24 fresh repository checkpoint

## Live inspection

- Repository: `m92523253-svg/AGI-x`
- Active experimental branch: `research/agix-xat-generalization-v1.2`
- Current branch head: `5a915c0be5a3f1b5f638dc6c41d03e2d2e950880`
- Frozen baseline: `baseline/agix-xat-0.2.1-live` at `ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74`; unchanged.
- PR #9: open, unmerged; draft state retained. Its head is `research/agix-xat-2.0-stage3` at `5f4ecca6d8dda688847d062720028f77970f75f7`. No merge or PR mutation performed.
- A fresh scan of the latest 100 repository Actions runs returned no runs whose head branch is the active generalization branch or frozen baseline. The latest active-branch CI evidence remains run `50815030989` on code commit `1d42851aa1cd0327964b172075407e481861cd25`; it is not evidence that the current branch head itself was tested.
- Newer repository activity exists on `main`, including PROMETHEUS RSI scheduled run `51592234531` (in progress at inspection) on `c4e57bde9239f37d463ebb3a9de9df22dd911eda`. This is a separate workflow/branch and is not AGI-XAT Stage 0/1 validation.

## Source audit finding

The current branch still contains `scripts/verify_polynomial_generalization_artifact.py`. Despite its “independent replay” label, it imports `build_experimental_task` from `agix_xat.experimental_tasks` and calls `task.evaluate(raw_output, {})`. That means task reconstruction and scoring share production implementation code. It validates artifact consistency and externally supplied identity/source-commit bindings, but it is not an independent mathematical evaluator.

The production task implementation is `agix_xat/generalization.py`, with task version `1.2.1` and evaluator ID `polynomial-exact-and-heldout-v1`. The live runner records seeds, two repetitions, Ollama model identity/digest, per-attempt outputs, task hashes and a SHA-256 sidecar. The historical 1.1.0 task and frozen 0.2.1 branch remain out of scope.

## Current evidence and limitations

- Last inspected active-branch CI: run [50815030989](https://github.com/m92523253-svg/AGI-x/actions/runs/50815030989), successful on `1d42851`; prior checkpoint reports 320 passed and 33 warnings.
- Last inspected live baseline: same run, six attempts, Qwen 2.5 3B Ollama digest `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`, mean score 0.1666666667, strict successes 0/6, repeat-score stability true. One runtime timeout and five model responses that did not solve the task. Stable failure is not competence.
- The artifact ZIP and raw JSON hashes were previously recomputed and recorded in `RUN_2026-12-23_STAGE0_STAGE1_CHECKPOINT.md`.
- No current-branch CI run was found in the latest 100 Actions runs. No new live experiment was launched in this inspection.

## Stage status

| Area | Status | Decision |
|---|---|---|
| Stage 0 artifact hashing, prompt/output capture and replay consistency | TESTED, NOT EXPERIMENTALLY VALIDATED | Existing replay and checksum checks are useful but do not establish independent mathematical verification. |
| Stage 0 external identity/source commit binding | TESTED, NOT EXPERIMENTALLY VALIDATED | Existing workflow passes expected model identity and GITHUB_SHA to verifier; no third-party signed attestation/immutable registry. |
| Stage 0 independent evaluator | IN PROGRESS | Source audit confirms verifier shares production task builder/evaluator. |
| Stage 1 polynomial reasoning/generalization | TESTED, NOT EXPERIMENTALLY VALIDATED | Last baseline 0/6 strict success; no learning or transfer evidence. |
| Persistent learning / cross-model transfer | NOT STARTED | No accepted paired treatment-control protocol. |
| Overall acceptance | NOT ACCEPTED | No basis for learning, transfer or general-intelligence claims. |

## Fresh public research scan — 2026-12-24

Recent reproducibility work reinforces the need to separate execution success from independent result verification:

- [ReproBoundary](https://www.alphaxiv.org/abs/2612.03381), submitted 2026-12-02, reports a benchmark of 47 paper-reproduction tasks and emphasizes independent metric recomputation and execution-trace checks. Its abstract reports only 23.9% execution success across 423 runs.
- [ReproBridge](https://www.alphaxiv.org/abs/2611.08452), submitted 2026-11-05, studies refined reproduction artifacts and a separate auditor; it motivates retaining environment setup, launchers, procedures and independently checked evidence.
- [Benchmarks as Measurement Instruments](https://arcxiv.org/abs/2612.12308), dated 2026-12-08, treats benchmark reliability as a measurement problem and distinguishes model signal from measurement error.

These papers are external context, not evidence about AGI-XAT's own performance.

## Next engineering action

Implement a genuinely separate polynomial replay oracle with its own seeded task reconstruction and exact-rational expression parser. It must not import `build_experimental_task`, `build_randomized_polynomial_task`, or the production evaluator. Differential-test it against the production evaluator over deterministic seeds and adversarial expressions. Wire the verifier to the oracle only after tests establish agreement on valid cases and rejection on malformed/unsafe cases. Then run the active-branch CI and preserve the logs/artifacts.

Do not preregister learning treatment until the independent oracle and timeout classification protocol are accepted. Do not merge PR #9, modify the baseline, deploy, publish, or update the public website.
