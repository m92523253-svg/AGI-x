# PROJECT PROMETHEUS — execution ledger

**Status:** ACTIVE — Stage 0 audit and first integrity repair underway  
**Evidence cut:** 2026-12-16  
**Repository:** `m92523253-svg/AGI-x`  
**Experimental branch:** `research/prometheus-csg`  
**Branch starting commit:** `ee4a6b5de03309058b7b35cb57232c04260e21a6`  
**Existing research PR:** [#9](https://github.com/m92523253-svg/AGI-x/pull/9) — preserved, open, draft, unmerged  
**Frozen baseline branch:** `baseline/agix-xat-0.2.1-live`

This ledger records observed repository facts and work performed on the PROMETHEUS branch. It is not a claim of completed AGI-XAT 2.0 capabilities.

## 1. Execution invariants

- AGI-XAT 0.2.1 benchmark source, tasks, evaluators, scores and historical artifacts are immutable.
- Existing Stage 3 research branch and PR #9 are preserved.
- PROMETHEUS work is isolated on `research/prometheus-csg`.
- No merge, release, deployment, Hugging Face upload or public project website update is authorised.
- Model-generated mechanisms remain untrusted until deterministic validation and independent evaluation pass.
- Negative and inconclusive experiments remain in the evidence record.

## 2. Repository audit

| Item | Observed state |
|---|---|
| Repository | Public GitHub repository; access confirmed |
| Default branch | `main` |
| Push permission | Confirmed |
| Repository size | 68,724 KB |
| Existing Stage 3 branch | `research/agix-xat-2.0-stage3` |
| Stage 3 head | `ee4a6b5de03309058b7b35cb57232c04260e21a6` |
| Existing PR #9 | Open, draft, unmerged |
| PR #9 base | `research/agix-xat-persistent-autonomy` |
| PR #9 head | `research/agix-xat-2.0-stage3` |
| PR #9 change scope | 451 commits, 73 changed files, +10,901 / -388 at audit |
| PROMETHEUS branch | Created from the exact Stage 3 head above |

The Stage 3 branch is substantially ahead of and diverged from `main` (982 commits ahead and 50 behind at the audit). It is therefore intentionally not rebased onto `main` as part of this work.

## 3. Frozen baseline integrity

The prior Stage 0 evidence audit records:

- Frozen benchmark source commit: `1c040b3a76d12493556ee340623e99dd455c7506`.
- Canonical baseline workflow run: [48935665751](https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751).
- Canonical baseline artifact: [16601269877](https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751/artifacts/16601269877).
- Baseline artifact ZIP SHA-256: `654cd6503d5e7da46003bbbe2afb2d99ced1d7099a9bc1c7d7626173c119e9d0`.
- Baseline snapshot: 60 attempts across ten domains, seeds 11/23/37, two repetitions.
- Task-specific scorecards included reasoning 4/6, learning 0/6, memory 4/6 and autonomy 0/6.

A fresh Git comparison from the frozen source commit to `baseline/agix-xat-0.2.1-live` reports exactly two added files: `xat-full-data/baseline-0.2.1/BASELINE_REPORT.md` and `xat-full-data/baseline-0.2.1/MANIFEST.sha256`. No benchmark source or task/evaluator changes appear in that comparison.

**Disposition:** baseline source preservation is supported by the repository comparison and historical artifact manifest. The original baseline is not modified by this branch.

## 4. Existing Stage 3 evidence and known limitations

The existing PR #9 records:

- Task 003 regression workflow run [49496041169](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041169): completed successfully.
- Paired frozen-baseline comparison workflow run [49496041218](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041218): workflow completed successfully; the artifact still requires inspection before any performance conclusion.
- Paired live experience-learning run [49496041292](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041292): workflow completed successfully, but both baseline and candidate means were 0.0; retrieval did not establish improvement.
- Verified learning / cross-model transfer run [49496041150](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041150): failed its independent promotion gate. Six candidate attempts retrieved experience but scored 0.0; no procedure was promoted and cross-model transfer was not run.
- Autonomous research cycle run [49496041155](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041155): workflow completed, but the experiment was inconclusive due to a planner/tool contract mismatch.
- Adversarial acceptance run [49496041193](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041193): workflow conclusion failed; detailed evidence must be reviewed before any diagnosis.

A successful workflow status is not interchangeable with a positive scientific result. The live-learning evidence above is negative and remains so.

## 5. First integrity defect identified and repaired on this branch

Inspection of `agix_xat/transfer.py::verify_transfer_report` found that the memory-transfer replay path recomputed the prompt hash and compared it with the registered task prompt, but did not also compare the recomputed hash with the artifact's recorded `prompt_sha256`.

The non-memory replay path compared the recomputed hash with the recorded hash but did not independently bind the stored prompt to the registered task prompt. Consequently, a prompt and its hash could be changed together without being rejected by the prompt-integrity check.

The PROMETHEUS branch now changes the replay contract to require both:

1. Recomputed hash equals the hash of the registered expected prompt.
2. Recomputed hash equals the recorded `prompt_sha256`.

The evidence comparison output was also made consistent for memory-transfer and non-memory attempts.

Regression tests added:

- Hash-only tampering is rejected.
- Prompt plus matching hash tampering is rejected.
- Memory-transfer recorded-hash tampering is rejected.

**Implementation status:** committed on this branch.  
**Verification status:** pending CI execution; do not mark the repair verified until the new tests run.

## 6. Swarm workstreams

The following independent workstreams have been initiated:

| Workstream | Responsibility | Status |
|---|---|---|
| Lead orchestrator | Repository audit, interfaces, integration, implementation and evidence ledger | Active |
| Research intelligence | Literature, closest prior art, implementable methods | Running |
| Architecture red team | Falsify assumptions, identify risks and simplify the prototype | Running |
| Independent evaluator | Frozen benchmark, controls, ablations and claim review | Planned |
| Security reviewer | DSL, sandbox, resource limits and provenance | Planned |
| Engineering modules | Hidden worlds, experimentalist, compiler, genomes and falsifier | Lead implementation underway |

The available connected agent capability currently supports independent research runs, not autonomous GitHub coding agents. No specialist coding agent is claimed to have committed code. The lead orchestrator is implementing repository changes directly and will integrate any returned research findings.

## 7. Task ledger

| Task | Owner | State | Acceptance evidence |
|---|---|---|---|
| P0-01 Repository and branch audit | Lead | VERIFIED | GitHub repository, branch, PR and compare results |
| P0-02 Frozen baseline integrity check | Lead | VERIFIED | Source-to-baseline comparison shows only two documentation additions |
| P0-03 Stage 3 evidence audit | Lead | IMPLEMENTED | This ledger; artifact review remains outstanding |
| P0-04 Transfer prompt-hash integrity repair | Lead | IMPLEMENTED | Code change and three regression tests; CI pending |
| P1-01 Hidden-rule world contracts | Lead | IN_PROGRESS | Five worlds, deterministic replay, isolated evaluator |
| P1-02 World-family implementation | Lead | NOT_STARTED | Tests and held-out evaluator results |
| P2-01 Experimentalist | Agent 04 / Lead | NOT_STARTED | Hypothesis discrimination and prediction-before-feedback tests |
| P3-01 Mechanism DSL/compiler | Agent 05 / Lead | NOT_STARTED | Type, contract and bounded-execution tests |
| P4-01 Causal Skill Genome | Agent 06 / Lead | NOT_STARTED | Versioned persistence and provenance tests |
| P5-01 Counterfactual falsifier | Agent 07 / Lead | NOT_STARTED | Counterexample and quarantine tests |
| P6-01 Recombination | Agent 08 / Lead | NOT_STARTED | Novel composition benchmark |
| P7-01 Cross-model transfer | Agent 09 / Lead | NOT_STARTED | Fresh-session controlled transfer |
| P8-01 Evolution | Agent 10 / Lead | NOT_STARTED | Lineage, regression and rollback tests |
| P9-01 Metacognition | Agent 11 / Lead | NOT_STARTED | Persistent capability graph and restart tests |
| P10-01 Independent evaluation | Agent 12 / Lead | NOT_STARTED | Frozen multi-seed ablations |
| P11-01 Release | Agent 14 / Lead | NOT_STARTED | Reproducible release manifest and archive |

## 8. Immediate next actions

1. Implement deterministic hidden-rule world contracts and five world families.
2. Add tests proving that the agent-facing session does not expose evaluator answer keys.
3. Add hypothesis and prediction records before feedback is revealed.
4. Run CI for the transfer-integrity repair and new world tests.
5. Inspect the existing frozen-baseline comparison artifact and adversarial run before designing replacement experiments.
6. Incorporate independent literature and red-team findings before freezing the first PROMETHEUS experiment protocol.

## 9. Completion semantics

- **IMPLEMENTED:** code or documentation exists.
- **TESTED:** named automated tests executed successfully.
- **VERIFIED:** an independent check supports the result.
- **REPRODUCED:** a separate run reproduces it from recorded configuration and evidence.
- **ACCEPTED:** all task-specific gates are satisfied.

No task is accepted solely on the assigned agent's assertion.
