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

Four independent research-agent runs have completed and their findings have been incorporated into the prior-art/red-team document and prototype design:

| Workstream | Responsibility | Status |
|---|---|---|
| Research intelligence | Prior art, methods, benchmarks and implementation options | COMPLETED |
| Architecture red team | Falsify assumptions, identify risks and simplify the prototype | COMPLETED |
| Causal identifiability reviewer | Exact SCM equivalence and counterfactual identification fixtures | COMPLETED |
| DSL/security reviewer | AST, interpreter, SQLite, provenance, composition and evaluator threat model | COMPLETED |
| Lead orchestrator | Repository audit, interfaces, integration, implementation and evidence ledger | ACTIVE |
| Independent benchmark evaluator | Frozen benchmark, controls, ablations and claim review | NOT YET CONNECTED |
| Specialist coding workers | Module implementation and pull-request patches | NOT YET CONNECTED |

The connected environment supports independent research-agent runs but did not provide a live autonomous GitHub coding-agent workspace. No specialist coding agent is claimed to have committed code. A persistent 15-role swarm scheduler is now implemented in `agix_xat/prometheus/swarm.py`, with a SQLite task ledger, dependency gates, bounded retries, restart recovery, independent review and separate acceptance. Its model-backed worker adapters are not yet wired. The lead orchestrator implemented the current repository modules directly.

## 7. Current implementation and CI status

The following modules and tests are now present on the PROMETHEUS branch:

- `agix_xat/prometheus/worlds.py`: five deterministic hidden-rule families, bounded action budgets, hashed world identifiers, public-state filtering and evaluator-held answer keys.
- `agix_xat/prometheus/experimentalist.py`: disagreement-based experiment selection, prediction-before-feedback records, candidate elimination and explicit misspecification.
- `agix_xat/prometheus/mechanisms.py`: restricted integer AST, static validation, bounded interpreter, preconditions and semantic port/context declarations.
- `agix_xat/prometheus/falsifier.py`: sealed held-out evaluation and reproducible counterexample extraction.
- `agix_xat/prometheus/genomes.py`: append-only SQLite genome versions, hash chaining, evidence-gated verification/transfer and quarantine/retirement.
- `agix_xat/prometheus/composition.py`: dependency-ordered pure composition with semantic type and context checks.
- `agix_xat/prometheus/identifiability.py`: exact rational binary SCM examples for observational/interventional equivalence and counterfactual non-identifiability.
- `agix_xat/prometheus/swarm.py`: persistent bounded role-based swarm scheduler and 15 default individual work packages.

Regression suites were added for worlds, experiment selection, mechanism compilation, end-to-end mechanism evaluation, genome lifecycle, falsification, composition, identifiability and swarm persistence.

**CI evidence:**
- Run [49738588633](https://github.com/m92523253-svg/AGI-x/actions/runs/49738588633): passed the then-current suite (359 tests) before composition, identifiability and swarm modules were added.
- Run [49739468900](https://github.com/m92523253-svg/AGI-x/actions/runs/49739468900): passed the suite and lint after the initial PROMETHEUS modules and prompt-integrity repair.
- Run [49740463804](https://github.com/m92523253-svg/AGI-x/actions/runs/49740463804): pending at this evidence cut; intended to validate the expanded implementation. Do not treat the expanded code as CI-verified until this run completes successfully.

The Task 003 workflow was updated to run Ruff against the PROMETHEUS package and its dedicated tests.

## 8. Updated task ledger

| Task | Owner | State | Acceptance evidence |
|---|---|---|---|
| P0-01 Repository and branch audit | Lead | VERIFIED | GitHub repository, branch, PR and compare results |
| P0-02 Frozen baseline integrity check | Lead | VERIFIED | Source-to-baseline comparison shows only two documentation additions |
| P0-03 Stage 3 evidence audit | Lead | IMPLEMENTED | Historical runs and known failures recorded; artifact deep-inspection remains outstanding |
| P0-04 Transfer prompt-hash integrity repair | Lead | TESTED | Hash-only and prompt-plus-hash tampering regressions passed in CI run 49739468900 |
| P1-01 Hidden-rule world contracts | Lead | IMPLEMENTED | Five world families and bounded public session interface |
| P1-02 World-family and identifiability implementation | Lead | IMPLEMENTED | Exact binary SCM equivalence fixtures and tests; expanded CI pending |
| P2-01 Experimentalist | Lead | IMPLEMENTED | Prediction-first disagreement selector and misspecification handling; expanded CI pending |
| P3-01 Mechanism DSL/compiler | Lead | IMPLEMENTED | Typed integer AST, bounded interpreter and semantic contracts; expanded CI pending |
| P4-01 Causal Skill Genome | Lead | IMPLEMENTED | Append-only SQLite versions, provenance and evidence-gated transitions; expanded CI pending |
| P5-01 Held-out falsifier | Lead | IMPLEMENTED | Counterexample extraction and sampled-test evidence; expanded CI pending |
| P6-01 Recombination | Lead | IMPLEMENTED | Typed, dependency-ordered composition prototype; novel-task benchmark pending |
| P7-01 Cross-model transfer | Agent 09 / Lead | NOT_STARTED | Fresh-session controlled transfer |
| P8-01 Evolution | Agent 10 / Lead | DEFERRED | Begin only after CSG beats flat executable cache |
| P9-01 Metacognition | Agent 11 / Lead | DEFERRED | Begin after persistence and transfer value are demonstrated |
| P10-01 Independent evaluation | Agent 12 / Lead | IN_PROGRESS | Independent controls and red-team protocol designed; frozen multi-seed ablations pending |
| P11-01 Persistent swarm scheduler | Lead | IMPLEMENTED | 15-role task graph, SQLite ledger, retries, restart recovery and separate review/acceptance; expanded CI pending |
| P12-01 Experimental release | Agent 14 / Lead | NOT_STARTED | Reproducible release manifest and archive |
## 9. Immediate next actions

1. Implement deterministic hidden-rule world contracts and five world families.
2. Add tests proving that the agent-facing session does not expose evaluator answer keys.
3. Add hypothesis and prediction records before feedback is revealed.
4. Run CI for the transfer-integrity repair and new world tests.
5. Inspect the existing frozen-baseline comparison artifact and adversarial run before designing replacement experiments.
6. Incorporate independent literature and red-team findings before freezing the first PROMETHEUS experiment protocol.

## 10. Completion semantics

- **IMPLEMENTED:** code or documentation exists.
- **TESTED:** named automated tests executed successfully.
- **VERIFIED:** an independent check supports the result.
- **REPRODUCED:** a separate run reproduces it from recorded configuration and evidence.
- **ACCEPTED:** all task-specific gates are satisfied.

No task is accepted solely on the assigned agent's assertion.
