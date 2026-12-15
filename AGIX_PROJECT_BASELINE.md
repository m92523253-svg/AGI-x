# AGI-X campaign baseline

**Evidence cut:** 2026-12-15 UTC  
**Repository:** https://github.com/m92523253-svg/AGI-x  
**Campaign branch:** campaign/global-visibility-2026-12  
**Base branch head:** ca6423ff13e5ac567b3147021a389890026cec49

## Identity

AGI-X is an experimental autonomous-intelligence research platform. It does not claim that AGI has been achieved. Its stated principle is to demonstrate capabilities through measurable, reproducible experiments rather than architectural claims.

AGI-XAT is a benchmark and experimental framework within AGI-X. Its current research line investigates learning, persistent experience, memory lifecycle, model routing, planning, self-correction, scientific task execution and metacognitive reporting. The current 2.0 work is on research branches and is not merged into main.

## Live repository facts

- Public repository; default branch: main; not archived.
- GitHub API snapshot: 1 star, 0 forks, 3 open issues, no declared repository license.
- Repository size reported by GitHub: 68,582 KB.
- Latest main head at evidence cut: ca6423ff13e5ac567b3147021a389890026cec49.
- Latest main commit timestamp: 2026-12-15 07:35:29 UTC.
- Main contains 144 tracked tree entries at the inspected commit.
- No src/ directory exists in the inspected main tree, although pyproject.toml configures setuptools package discovery under src and declares agix CLI entry points. The README's documented clean-install route is therefore unverified and likely blocked.
- No LICENSE file was present in the inspected main tree; GitHub repository metadata reports license=null. Do not describe the repository as OSI-licensed until the owner selects and adds a license.
- Main contains a root README, architecture/research/benchmark docs, an experimental Angelina engine and its regression tests, numerous historical ZIP archives, and Stage 8.14.4.7 release material.

## Branch map

| Branch | Observed head | Interpretation |
|---|---|---|
| main | ca6423ff13e5ac567b3147021a389890026cec49 | Public project entry point; not the full current AGI-XAT research implementation |
| feature/task-003-agix-awakening-test | 435d4771b3b46331f9333e943753422d2cf1eea6 | Historical Task 003 / XAT baseline line |
| research/agix-xat-persistent-autonomy | eab17f01574a79fdd01696040f12a3c99832b37a | Persistent-autonomy integration base |
| research/agix-xat-2.0-stage3 | ee4a6b5de03309058b7b35cb57232c04260e21a6 | Current inspected Stage 3 integration branch, including PR #19 |
| research/agix-xat-generalization-v1.2 | Present in live branch listing | Separate polynomial generalization workflow line |
| baseline/agix-xat-0.2.1-live | ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74 | Frozen historical baseline branch; preserve unchanged |

## Pull request state

- PR #19, polynomial generalization and replay hardening, is merged into the Stage 3 research branch.
- PR #9, AGI-XAT 2.0 persistent intelligence integration, remains open and unmerged into main.
- PR #16, XAT browser/conversational platform integration, remains open.
- Internal PR merge counts are project activity, not external adoption.

## Implemented or experimentally exercised

- Main contains an experimental bounded Angelina execution engine with strategies, caller-supplied verification, JSON attempt history and resumable objective checkpoints.
- Angelina has 11 named regression tests and a CI workflow targeting Python 3.11, 3.12 and 3.13. The latest inspected Angelina CI run passed on parent commit 57c0d960bef959971453ec0b1d0520104ae4a87c; the current main commit adds documentation only.
- AGI-XAT Stage 3 contains model/provider adapters, job and runtime integration, memory/storage code, task/evaluator definitions, experiment scripts, and a polynomial generalization runner plus replay verifier.
- Task 003 CI and runtime-integration workflows passed on Stage 3 head ee4a6b5de03309058b7b35cb57232c04260e21a6.
- The latest paired workflow run inspected (49496041218) completed its paired-live-comparison job and uploaded an artifact. A green workflow/job means execution completed; it does not itself mean the candidate outperformed baseline.

## Tested results and limitations

- Frozen AGI-XAT 0.2.1 baseline: 60 attempts across 10 domains, seeds 11/23/37, two repetitions. The inspected Stage 0 audit reports 30/30 repeated task/seed scores stable. Task-specific scores include reasoning 4/6, learning 0/6, memory 4/6 and autonomy 0/6.
- Historical 42-attempt regression: 18 full successes, 12 partial, 12 failures; 20/21 task-seed pairs had identical status and score across repetitions. Nine attempts lacked attempt-level model metadata; the run did not include a model-weight digest.
- Two 24-attempt affected-domain retests: learning improved from 0/6 to 6/6 full successes in both retests; creativity remained 0/6 full successes, scientific research 0/6, and autonomy 0/6. The retests lacked complete immutable model-digest provenance.
- Stage 3 post-merge 24-attempt domain regression reported 23/24 full successes across four assessed domains, with one token-budget failure. This is bounded regression evidence, not a 10-domain or general-intelligence result.
- Current live paired learning/holdout runs reported baseline mean 0.0 and candidate mean 0.0; no strict improvement and no promoted verified procedure.
- Polynomial induction v1.2.1 live baseline: 6 attempts, mean descriptive score 0.1042, 0/6 strict successes, repeat stability false; in-repository independent replay passed all six raw attempts. This is a negative baseline and an evaluator/runner integrity result, not learning or generalization success.
- A separate research-cycle run was inconclusive after a planner/tool-contract failure.

## What remains experimental or unproven

- Persistent learning that produces measurable improvement on unseen holdouts.
- Verified procedural-memory promotion under the frozen M3 gate.
- Cross-session and cross-model transfer using a previously verified procedure.
- Cross-provider transfer.
- Broad generalization beyond the narrow task families tested.
- Long-duration autonomous research campaigns satisfying the complete frozen M1-M6 acceptance criteria.
- Independent third-party replication or attestation.
- Production readiness, security certification, or proven AGI.

## Safe public claims at this evidence cut

1. AGI-X is an experimental open-source research project; AGI status is not claimed.
2. AGI-XAT 2.0 is an active research-branch implementation, not a merged or production-ready release.
3. The repository contains reproducibility-focused workflows, bounded agent runtime components, persistent-memory interfaces, and replay-verification code.
4. The project has published both positive task-specific regressions and negative live-model results, including failed attempts.
5. The polynomial benchmark runner and in-repository replay verifier executed a six-attempt negative baseline with replay integrity passing.

Do not claim achieved AGI, generalized autonomous learning, successful cross-model transfer, third-party independent verification, external adoption, or a clean install until the corresponding blockers are resolved.

## Key blockers before outreach

1. Reconcile the main-branch source layout with pyproject.toml and README installation instructions.
2. Select and add an explicit repository license.
3. Publish a minimal clean-checkout quickstart that succeeds from main.
4. Provide a single, clearly identified AGI-XAT research entry point with pinned branch/commit and downloadable raw artifacts.
5. Ensure benchmark claims link directly to run manifests, raw attempts, checksums and replay output.
6. Keep the frozen baseline unchanged.
