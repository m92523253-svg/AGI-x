# AGI-X global visibility campaign — interim execution report

**Report date:** 2026-12-15 UTC  
**Campaign branch:** campaign/global-visibility-2026-12  
**Base commit:** ca6423ff13e5ac567b3147021a389890026cec49  
**Status:** PHASE 0 COMPLETE; PHASE 1 AUDIT COMPLETE AS DOCUMENT REVIEW; PHASES 2-4 PREPARED; PHASES 5-8 NOT EXECUTED.

## Executive summary

The live repository was inspected. The current AGI-XAT research implementation was located on research branches rather than assumed to be on main. The campaign identified a serious main-branch packaging mismatch and the absence of an explicit repository license. Those are material barriers to legitimate open-source adoption and should be fixed before broad promotion.

The AGI-XAT evidence is mixed. The frozen baseline remains intact. Some bounded task-specific regression results are positive, but current live paired learning results have not demonstrated improvement, cross-model transfer was skipped after the promotion verifier rejected the candidate, and the polynomial induction baseline had 0/6 strict successes. The in-repository replay verifier passed all six polynomial attempts; this is not third-party attestation.

Eighteen external GitHub destinations have now been investigated. Two remain conditional research candidates, but both are deferred pending fit/readiness checks; the other repositories were deferred or rejected based on explicit scope, activity, evidence or star-threshold rules. No external PR was submitted. Three community drafts were prepared but not published.

## What was executed

1. Inspected live repository metadata, main branch head, full branch list, commit history, pull requests, releases, workflows and tree structure.
2. Identified the current Stage 3 AGI-XAT research head and the frozen 0.2.1 baseline branch.
3. Inspected main README, package metadata, contribution guide, architecture, benchmark and research documentation, Angelina engine/test/workflow, and AGI-XAT reports/workflows/verifier.
4. Inspected current Task 003 workflow runs and artifacts.
5. Researched 12 external GitHub destinations and inspected several destination contribution policies.
6. Prepared campaign audit, evidence matrix, demo draft, target research, compliance report, publication drafts and scorecards.
7. Found an existing isolated campaign branch based on main, containing the first set of campaign artifacts. This continuation added the live evidence supplement and updated the evidence, target-policy, compliance, demo and scorecard records. No source code, historical baseline, release, or public project website was modified.

## Principal findings

### Blocker A — package layout

Main README instructs users to install the package and run tests with PYTHONPATH=src. pyproject.toml discovers packages under src and declares agix CLI entry points. The inspected main tree has no src/ directory. A clean clone/install has not been verified and is likely blocked. Do not advertise a working quickstart until repaired and tested.

### Blocker B — no license

The repository has no LICENSE file and GitHub metadata reports license=null. A public repository is not automatically open-source licensed. The owner must select a license before external contribution invitations and open-source directory submissions.

### AGI-XAT evidence boundary

- Frozen 0.2.1 baseline: 60 attempts, 10 domains, 30/30 repeated task/seed scores stable in the inspected Stage 0 audit.
- 42-attempt regression: 18 full, 12 partial, 12 failures.
- Two 24-attempt retests: learning task 6/6 full; creativity, science and autonomy 0/6 full in both.
- Stage 3 24-attempt domain regression: 23/24 full successes in four bounded domains.
- Current live paired learning comparisons: baseline 0.0 and candidate 0.0; no strict improvement and no verified procedure promoted.
- Polynomial induction v1.2.1: 0/6 strict successes; in-repository replay passed six attempts.
- Phase 2 frozen M1-M6 acceptance remains NOT OPEN.

### External target status

Eighteen targets were investigated and dispositioned. Best current candidates:
- korchasa/awesome-ai-agents — investigate exact automated-list submission format.
- onishimura/awesome-ai-agent-evals — consider a benchmark-only entry after final reproducibility packaging.

No external submission is ready to publish today. Some targets have hard exclusions or requirements the project does not meet.

## Actions not executed

- No external pull requests were created or submitted.
- No community posts were published.
- No stars, forks, users, endorsements or partnerships were manufactured.
- No code was changed on main.
- No historical benchmark or release was modified.
- No update was published to the project's public website.
- No independent human or separate autonomous reviewer was available; the quality review is a documented second-pass checklist, not a third-party audit.
- No clean local clone/build/test was run in this session.

## Current deliverables

- AGIX_PROJECT_BASELINE.md
- AGI-X_TECHNICAL_AUDIT.md
- AGI_XAT_EVIDENCE_AUDIT.md
- AGIX_THREE_MINUTE_DEMO.md
- AGIX_GITHUB_TARGET_RESEARCH.md
- AGIX_SUBMISSION_COMPLIANCE_REPORT.md
- AGIX_PUBLICATION_ASSETS/
- AGIX_CAMPAIGN_QUALITY_REVIEW.md
- AGIX_EXTERNAL_SUBMISSIONS.csv
- AGIX_COMMUNITY_ENGAGEMENT.md
- AGIX_VISIBILITY_SCORECARD.md
- AGIX_TECHNICAL_CREDIBILITY_SCORECARD.md

## Recommended next execution gates

1. Resolve the main package layout and add a project-owner-selected license.
2. Run a clean checkout installation and deterministic quickstart; publish exact command/output.
3. Retrieve and retain current raw AGI-XAT artifacts with hashes, including current paired comparisons and all failures.
4. Complete the frozen M1-M6 acceptance criteria without changing the baseline.
5. Inspect the exact submission format and automated gates for korchasa/awesome-ai-agents and onishimura/awesome-ai-agent-evals.
6. Prepare one-entry PR patches and submit only after a fresh policy check and independent review.
7. Publish one community introduction only after the reproducible demo is verified.
8. Track actual accepted PRs, external discussions and independent reproductions; do not optimize for star count alone.

The campaign has begun and produced inspectable research artifacts. It has not completed the external visibility phase, and no external recognition is claimed.


## Subsequent live evidence update (2026-12-15)

A new artifact-backed evidence update was added after the initial campaign report: [AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md](AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md).

The most important new result is paired Stage 3 run [49496041218](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041218): 60 baseline and 60 candidate attempts, 30/30 repeated task/seed scores stable in both arms, with candidate full success on nine of ten one-task-per-domain development domains. Metacognition remained 0/6. The comparison has an Ollama API endpoint difference and incomplete per-attempt baseline identity metadata, so it is positive task-specific regression evidence, not a general capability or intelligence claim.

The positive regression does not resolve the separate learning and safety gates. Run [49496041292](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041292) found no strict paired experience-learning improvement (0.0 vs 0.0); run [49496041150](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041150) promoted no verified procedure and skipped cross-model transfer; run [49496041193](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041193) failed its adversarial smoke-test acceptance predicate. Run [49496041168](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041168) produced 23/24 full successes across four domains, with one learning token-budget failure.

The campaign branch and its first set of audit deliverables were already present in the live repository when this continuation began; this continuation added the live evidence update and is reviewing/extending those artifacts. No external PRs or community posts have been submitted. The package-layout and license blockers remain unresolved, and the public project website remains untouched.


## Campaign artifact inventory update — 2026-12-15

Additional files added to this branch:
- [AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md](AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md)
- [AGIX_PROJECT_BASELINE_UPDATE_2026-12-15.md](AGIX_PROJECT_BASELINE_UPDATE_2026-12-15.md)

The campaign branch now records 18 destinations investigated. No destination is currently cleared for immediate submission: korchasa remains conditional pending exact entry/maintainer expectations and project readiness; onishimura is deferred because the current benchmark catalogue does not cleanly fit its specialized sections. Two further candidates have explicit minimum adoption thresholds that AGI-X does not meet.

The fresh 60-vs-60 Stage 3 paired regression is positive on nine of ten development tasks, but separate live experience-learning and verified-transfer gates remain negative, and the live adversarial smoke test failed its declared call-bound predicate. See the evidence update for exact run IDs, artifacts and limitations.


## Main-branch packaging and licensing forensic pass — 2026-12-15

A complete recursive tree query of `main` at `ca6423ff13e5ac567b3147021a389890026cec49` returned 144 entries with no truncation. The tree has no `src/`, `agix/`, or `agix_xat/` package, but the main `pyproject.toml` discovers packages under `src`, declares four console entry points into absent `agix.*` modules, and the root `__init__.py` imports absent `agix.continuity`. The README install instructions are not supported by the tracked main tree. This is not safely repairable by changing the setuptools search path alone; doing so would leave absent imports and commands. The Stage 3 research branch has a separate `agix_xat/` tree, but does not contain the missing `agix/` modules and is intentionally not copied into main.

The main tree has no `LICENSE`, `LICENCE`, or `COPYING` file. Because the repository contains numerous historical archives and imported materials, a blanket license cannot responsibly be added until provenance and redistribution rights are inventoried and the owner explicitly selects a license. The repository should currently be described as public but unlicensed, not as open source.

A detailed forensic report was added: [AGIX_MAIN_BRANCH_PACKAGING_LICENSE_FORENSIC_AUDIT_2026-12-15.md](AGIX_MAIN_BRANCH_PACKAGING_LICENSE_FORENSIC_AUDIT_2026-12-15.md).

Two destination-specific candidate patches were prepared and committed under `campaign/patches/` for Git-Deoloper/Awesome-AI-Agents and korchasa/awesome-ai-agents. They use each target's observed README structure and factual, non-AGI wording. Neither was submitted: Git-Deoloper requires a fork and the connected GitHub tools do not expose fork creation; korchasa has no contribution guide or structured data source, so its PR workflow is not confirmed. Both patches remain drafts, not approved submissions. External PRs submitted: 0; external repositories modified: 0.

No code, release, baseline, or public website was modified. The campaign branch contains only campaign documentation and candidate patch artifacts. The package and license blockers remain unresolved; no successful clean install or wheel build is claimed.


## Archive-backed packaging correction — 2026-12-15

The packaging finding was refined after recovering the existing Stage 8.14.4.7 validation report. The validated 17,561,496-byte cumulative source ZIP is present in the repository. Its existing validation report records 262 passing tests and a successful wheel build from the extracted archive. The issue is that the GitHub `main` checkout does not unpack that source tree, while the former README quickstart instructed users to install directly from the checkout root. The release archive is not represented as broken; the repository-root quickstart was inaccurate.

To correct the user path without altering the runtime archive or historical source, draft PR [#21](https://github.com/m92523253-svg/AGI-x/pull/21) was opened. It updates the README to install from the validated archive, discloses the unlicensed status, and adds an archive extraction/install/test/CLI CI workflow. Workflow [49543229424](https://github.com/m92523253-svg/AGI-x/actions/runs/49543229424) was observed queued and then in progress; its result remains pending and is not claimed as passing. The PR is draft, open, unmerged. Main remains unchanged.

This does not resolve the license blocker. No license was added because rights and provenance for the historical archives and imported materials have not been established. The owner must choose a license and confirm the scope of material they have rights to license before a top-level license can be added.


## CI reproduction and licensing inventory — 2026-12-15

The archive-backed install workflow on draft PR #21 completed successfully: [run 49543718999](https://github.com/m92523253-svg/AGI-x/actions/runs/49543718999). On Python 3.11 it extracted the Stage 8.14.4.7 source ZIP, installed the editable package and development dependencies, compiled `src/agix`, ran **263 passed, 1 warning**, and verified `agix-peer --help`. Documentation quality also passed in [run 49543719015](https://github.com/m92523253-svg/AGI-x/actions/runs/49543719015).

The first unconstrained run failed one legacy test because FastAPI 0.168.1 changed route-registration internals; the test assumes every `app.routes` object has a `.path` attribute. The documented test environment is now pinned to FastAPI 0.115.x. The package metadata itself still permits newer versions, so the legacy test should be modernized before that test constraint is removed. The passing result is explicitly tied to the tested FastAPI range.

A CI inventory scanned the 322-entry release archive and 23 nested historical ZIPs one level deep. It found no license-named paths in the outer archive or inspected nested archives, no SPDX/copyright/license markers in 171 inspected package/metadata files, and no license field/classifiers in package metadata. This does not prove ownership or the absence of third-party code. The detailed scan is recorded in `AGIX_ARCHIVE_LICENSE_PROVENANCE_SCAN_2026-12-15.md`. A blanket license remains legally blocked pending the owner's rights/provenance confirmation and explicit license selection.

PR #21 remains draft, open and unmerged. The root checkout's misleading installation instructions now have a tested archive-backed correction proposed. No changes were made to main, historical archives, frozen baselines, the research branch, or the public project website.


## Repository-wide license scan — 2026-12-15

The inventory was expanded from the Stage 8.14.4.7 source archive to all top-level ZIP assets in `main`: 65 ZIP files were found, with 5 byte-identical duplicate copies (60 unique contents). The scan found four separate license files across two bundled archives:

- `HAGI.zip/HAGI/LICENSE`: Apache License 2.0.
- `grok-workspace-1.zip`: three skill-specific MIT license files carrying `Copyright (c) 2026 0x0funky` (the byte-identical `grok-workspace.zip` duplicate contains the same content).

The Stage 8.14.4.7 runtime source archive itself has no license-named path, no license field/classifiers in `pyproject.toml`, and no SPDX/copyright/license markers in 171 inspected package/metadata files. The root scan found no copyright/SPDX markers in 53 repository text/source files. Other ZIP archives had no license-named paths detected by the one-level scan. This does not establish ownership of those unmarked files, and archives nested more than one level were not recursively inspected.

A license-scope recommendation and a separate third-party notices draft were added to the campaign branch. The recommendation is Apache-2.0 for clearly identified AGI-X-authored code only, if the owner confirms rights and authorizes it; HAGI and Grok-workspace components must remain under their own notices. No root LICENSE was added. The project remains public but without a declared repository-wide license.


## Final verified packaging disposition — 2026-12-15

The archive-backed install correction is now **merged into main** via [PR #21](https://github.com/m92523253-svg/AGI-x/pull/21), merge commit [65f16b7](https://github.com/m92523253-svg/AGI-x/commit/65f16b7b0fe73958ff6f800aa5c7acefa6a83c17). The main README no longer tells users to install from the incomplete Git checkout root; it directs them to the validated Stage 8.14.4.7 cumulative source archive and its actual package root. A permanent GitHub Actions workflow now checks archive extraction, install, compile, test, CLI, and license inventory.

The final merged-head CI passed: [archive install run 49544587591](https://github.com/m92523253-svg/AGI-x/actions/runs/49544587591) — **263 passed, 1 warning**, compileall passed, and `agix-peer --help` passed. [Documentation quality run 49544587610](https://github.com/m92523253-svg/AGI-x/actions/runs/49544587610) also passed. The documented test setup pins FastAPI 0.115.x because one legacy route-registration test is incompatible with newer route-object internals; the source archive metadata itself still permits later versions.

The repository-wide license blocker is **not legally cleared**. The scan identified separate Apache-2.0 HAGI and MIT Grok-workspace skill components, including a third-party copyright notice for `0x0funky`; many other archives have no license/provenance markers. A scoped Apache-2.0 recommendation and third-party notice inventory are drafted, but no root license was added. The owner must confirm rights and approve the scope before a license can be granted.

Two destination-specific external contribution patches remain prepared but unsubmitted: Git-Deoloper/Awesome-AI-Agents and korchasa/awesome-ai-agents. The GitHub connection has no fork-creation operation, and korchasa's contribution workflow is unclear. External PRs submitted: 0. No third-party repository was changed.

The two external candidate patch files were rechecked against the current target README files after preparation: both insertion rows and their surrounding context lines match. This is context validation only; neither patch was applied to or submitted to the third-party repositories.


## Owner-authorized scoped license merged — 2026-12-15

The project owner confirmed sole ownership of original AGI-X work and authorized the previously recommended Apache-2.0 grant for that original work only. PR [#22](https://github.com/m92523253-svg/AGI-x/pull/22) was merged into `main` as [`8c9224d`](https://github.com/m92523253-svg/AGI-x/commit/8c9224d9b30fc43702909eafdcf6f12699399371).

The merge adds a scoped Apache-2.0 LICENSE, explicit [LICENSE-SCOPE.md](https://github.com/m92523253-svg/AGI-x/blob/main/LICENSE-SCOPE.md), [THIRD_PARTY_NOTICES.md](https://github.com/m92523253-svg/AGI-x/blob/main/THIRD_PARTY_NOTICES.md), and a README license section. The grant covers only the enumerated AGI-X-authored source, tests, project configuration, CI workflows, and project documentation. All ZIP archives, financial datasets, generated artifacts, imported/unknown-provenance materials, and files not affirmatively listed are excluded. HAGI's own Apache-2.0 and Grok-workspace skill MIT notices remain separate.

Validation on the PR head passed:
- Documentation quality: [run 49546778237](https://github.com/m92523253-svg/AGI-x/actions/runs/49546778237) — PASS.
- Archive install verification: [run 49546778537](https://github.com/m92523253-svg/AGI-x/actions/runs/49546778537) — PASS; 263 tests passed, 1 warning; package compile, install, archive provenance inventory, and `agix-peer --help` all passed.

The merged commit was verified as the current `main` HEAD. This resolves the declared-license blocker for the scoped original AGI-X work, not for excluded archives or data.

## External contribution submission status

The Git-Deoloper/Awesome-AI-Agents target's current CONTRIBUTING.md explicitly requires forking, a feature branch, a concise table row, a PR title in the form `Add: ToolName to CategoryName`, and an accurate description of at most 150 characters. It also states contributions are licensed under that repository's Apache-2.0 license. The prepared AGI-X row was checked against the README insertion context. The available GitHub connector does not expose fork creation, and the user's TinyFish GitHub browser profile is not signed in; therefore no external fork or PR was created. The korchasa target remains deferred because its contribution workflow is not sufficiently explicit. External PRs submitted remain 0; no third-party repository has been modified.

## Owner-authorized licensing and distribution completion — 2026-12-15

The project owner explicitly confirmed sole ownership of the original AGI-X work and authorized Apache-2.0 for that work only. The licensing foundation was merged in [PR #22](https://github.com/m92523253-svg/AGI-x/pull/22). The distribution and metadata completion was merged in [PR #25](https://github.com/m92523253-svg/AGI-x/pull/25), merge commit [2d430dd](https://github.com/m92523253-svg/AGI-x/commit/2d430dd0badf03ef96891286b13b9807bb34c577).

Main now contains:
- canonical Apache License 2.0 text;
- an explicit `LICENSE-SCOPE.md` that limits the grant to identifiable original AGI-X-authored work owned by the project owner;
- `NOTICE` and `THIRD_PARTY_NOTICES.md` preserving the separate HAGI Apache-2.0 component and Grok-workspace MIT notices;
- README disclosure without the former contradictory "no license" statement;
- package metadata `license = { file = "LICENSE" }` and the Apache-2.0 classifier.

The archive-install workflow now overlays LICENSE, NOTICE, LICENSE-SCOPE.md, and THIRD_PARTY_NOTICES.md into the extracted cumulative source, updates the extracted package metadata, validates installation/compile/tests/CLI, creates a new self-contained licensed ZIP, enforces the 25 MB limit, and uploads the ZIP as a GitHub Actions artifact. Historical ZIPs remain unchanged.

Final verification: [workflow run 49547823357](https://github.com/m92523253-svg/AGI-x/actions/runs/49547823357) completed successfully. It reports **263 passed, 1 warning**, package installation passed, compilation passed, `agix-peer --help` passed, and the licensed archive was built at **18,484,089 bytes**. The artifact is `agix-stage8.14.4.7-apache2-source` (15,697,672 bytes compressed as the Actions artifact; SHA-256 digest `bcc267015ca686cc24fe1133c9da927f7ab6b380222b74204b7554d73657f51d`). It is available from the run's Artifacts section and expires 2027-03-15.

The legal grant does not cover HAGI as an AGI-X-owned component, the Grok-workspace skills attributed to `0x0funky`, third-party dependencies, generated data, datasets, model weights, historical ZIP archives as a whole, or unknown-provenance materials. Those exclusions remain explicit.

External contribution patches remain prepared and context-validated. External PRs submitted: 0. The GitHub connection exposes no fork-creation action, and the connected tools do not have write access to the destination repositories; therefore no third-party repository was modified and no maintainer process was bypassed.


## Final packaging and licensing resolution — 2026-12-15

The project owner explicitly confirmed sole rights to original AGI-X work and authorized Apache-2.0. The scoped license and supporting notices are now on `main` through [PR #25](https://github.com/m92523253-svg/AGI-x/pull/25), merge commit `2d430dd0badf03ef96891286b13b9807bb34c577`. The scope is explicit: original AGI-X-authored source, tests, configuration, CI, documentation, and identifiable original AGI-X source in the Stage 8.14.4.7 cumulative distribution are covered. HAGI, Grok-workspace skills attributed to 0x0funky, nested archives, imported/third-party materials, data, generated outputs, and unknown-provenance files remain excluded. The original historical source archive was not modified.

The archive-install workflow was extended to inject `LICENSE`, `LICENSE-SCOPE.md`, `NOTICE`, and `THIRD_PARTY_NOTICES.md` into a new self-contained distribution and set package metadata to reference the license. Final CI [run 49547823357](https://github.com/m92523253-svg/AGI-x/actions/runs/49547823357) passed: **263 tests passed, 1 warning**, compileall passed, `agix-peer --help` passed, package metadata validation passed, and the licensed ZIP was built and uploaded. Documentation quality passed in [run 49547823087](https://github.com/m92523253-svg/AGI-x/actions/runs/49547823087).

The licensed source ZIP is 18,484,089 bytes (under the 25 MB project limit), with 755 entries. Independent inspection confirmed that it contains all four license/notice documents, a `pyproject.toml` whose project license field references `LICENSE`, and the `src/agix/` package tree. SHA-256: `4861016e02a036ea3a07b4080808a310b0627cd7f540e8b0f5376090d2f0abbd`.

Two destination-specific patches remain prepared and context-verified: Git-Deoloper/Awesome-AI-Agents and korchasa/awesome-ai-agents. Both now disclose the scoped Apache license and avoid AGI claims. Neither was submitted: Git-Deoloper requires a fork and PR, but no fork-creation action is available through the connected GitHub tools; korchasa welcomes PRs but its exact submission contract remains unclear. No external repository was changed. Other targets retain explicit star, adoption, or category-fit blockers. External PRs submitted: 0; external posts: 0; no artificial engagement.

The campaign is therefore no longer blocked by the main package quickstart or the absence of an AGI-X license. It has not yet achieved external acceptance, adoption, or independent recognition. No project website publication was made.


## Quickstart distribution link and manifest — 2026-12-15

[PR #27](https://github.com/m92523253-svg/AGI-x/pull/27) is merged as `8699d76f411646aa94ebd928804583183a2f9c19`. The main README quickstart now points to the self-contained Apache-2.0 source artifact rather than the historical ZIP that lacks embedded license documents. The README also explains the two-layer Actions artifact download and the 90-day retention period.

The latest artifact from [run 49548713438](https://github.com/m92523253-svg/AGI-x/actions/runs/49548713438) is artifact [16882604267](https://github.com/m92523253-svg/AGI-x/actions/runs/49548713438/artifacts/16882604267). Its inner source ZIP is 18,484,092 bytes, 755 entries, and SHA-256 `f32c991c4d6627c677f5adb99bda5136a0cdacfd1fec336f38ca9302b3606377`. The archive includes LICENSE, LICENSE-SCOPE.md, NOTICE, THIRD_PARTY_NOTICES.md, and a package metadata license reference. The manifest is `AGIX_LICENSED_DISTRIBUTION_MANIFEST_2026-12-15.md` on this campaign branch.
