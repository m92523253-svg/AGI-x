# AGI-X visibility scorecard

**Baseline date:** 2026-12-15 UTC  
**Source:** Live GitHub repository API snapshot and campaign activity log.

| Metric | Baseline / campaign result | Status |
|---|---:|---|
| GitHub stars | 1 | Live API observed |
| Forks | 0 | Live API observed |
| Open issues | 3 | Live API observed |
| External targets investigated | 18 | Executed |
| Conditional research candidates | 2 | korchasa and onishimura; both deferred pending fit/readiness checks |
| Compliance-approved with requirements | 0 | No target currently clears all fit and project-readiness gates |
| PR patches prepared | 2 | Candidate patches prepared for korchasa and Git-Deoloper; neither cleared for submission |
| External PRs submitted | 0 | Verified |
| External PRs accepted | 0 | Verified |
| External PRs rejected | 0 | Verified |
| Community drafts prepared | 3 | Executed |
| Community posts submitted | 0 | Verified |
| External discussions generated | 0 | Verified |
| External contributors attributable to campaign | 0 / unavailable | No campaign submissions yet |
| Referral traffic | Unavailable | No analytics access |

## Interpretation

The current star count is a baseline, not a performance target. No artificial engagement was generated. The campaign has produced research and internal artifacts but has not yet generated external visibility or adoption.


## Follow-up evidence note — 2026-12-15

The target-research inventory has expanded from 12 to 18 repositories after six additional relevant lists were inspected. These are not all qualified or submission-ready: the additional candidates have explicit minimum-star/adoption thresholds that AGI-X does not currently meet. The number of investigated destinations is not a measure of external reach. External PRs submitted and accepted remain 0; community posts submitted remain 0.


## Packaging and patch-preparation update — 2026-12-15

A complete recursive `main` tree inspection found no `src/`, `agix/`, or `agix_xat/` package, although `pyproject.toml` declares package discovery under `src`, imports `agix.*` in the root module, and exposes `agix.*` CLI entry points. The root install instructions therefore remain unverified and the metadata references absent modules. The repository also has no LICENSE file. A forensic audit was committed to the campaign branch.

Two destination-specific candidate README patches were prepared and stored under `campaign/patches/`: korchasa/awesome-ai-agents and Git-Deoloper/Awesome-AI-Agents. Both remain prepared-not-submitted. The Git-Deoloper guide requires a fork and PR; the GitHub connection exposes no fork-creation operation. The korchasa README welcomes PRs but exposes no contribution guide or structured data source; its submission workflow remains unclear. No external repository was changed.


## Packaging and license audit result — 2026-12-15

The archive-backed installation PR #21 has passing CI on Python 3.11: 263 tests passed, 1 warning; compileall and `agix-peer --help` passed. The README now directs users to the validated source archive instead of attempting to install from the incomplete Git checkout root. PR #21 remains draft/open/unmerged.

The expanded license inventory found 65 root ZIP assets (60 unique), including separate Apache-2.0 and MIT-licensed bundled components. No repository-wide license was added. Candidate third-party notices and an owner-approval license scope are drafted; legal clearance remains zero until the owner confirms rights and authorizes a license.


## Final disposition — 2026-12-15

- Main-branch user-facing install path: **RESOLVED** — PR #21 merged as `65f16b7`; main README directs installation to the validated Stage 8.14.4.7 source archive.
- Archive install CI: **PASS** — 263 passed, 1 warning; compileall and `agix-peer --help` passed.
- Documentation quality: **PASS**.
- Repository-wide license: **BLOCKED pending owner rights confirmation and authorization**; no blanket license added.
- Third-party components identified: HAGI Apache-2.0; three Grok workspace MIT notices attributed to `0x0funky`.
- External contribution patches prepared: 2; external PRs submitted: 0; no third-party repository changed.


## Owner-authorized license and external submission update — 2026-12-15

- Scoped Apache-2.0 license for enumerated original AGI-X work: **MERGED** in PR #22, commit `8c9224d`.
- License CI: **PASS** — docs quality run 49546778237; archive install run 49546778537; 263 passed, 1 warning.
- License exclusions: all ZIP archives, datasets, generated outputs, unknown-provenance and third-party materials; HAGI Apache-2.0 and Grok-workspace MIT notices retained separately.
- Git-Deoloper/Awesome-AI-Agents: target rules verified; submission patch context checked; external fork/PR blocked because no GitHub browser sign-in profile is connected and GitHub connector has no fork operation.
- korchasa/awesome-ai-agents: deferred; contribution process not sufficiently specified.
- External PRs submitted: 0. No third-party repository changed.

## Licensing and source distribution — verified 2026-12-15

- Original AGI-X project work: **Apache-2.0 licensed**, owner-authorized.
- Scope: explicitly limited in `LICENSE-SCOPE.md`; third-party and unknown-provenance materials excluded.
- Root license, scope, NOTICE, third-party notices: merged in PR #22.
- Package metadata, README correction, and licensed archive packaging: merged in PR #25 as `2d430dd`.
- Final CI: **PASS** — 263 tests passed, 1 warning; install, compile, CLI, archive checks passed.
- Self-contained licensed source ZIP: **18,484,089 bytes**, below 25 MB; Actions artifact digest `sha256:bcc267015ca686cc24fe1133c9da927f7ab6b380222b74204b7554d73657f51d`.
- Historical archives: unchanged.
- External destination PRs: 0 submitted; 2 patches remain prepared. Fork creation and third-party repository write access are unavailable through the connected GitHub tools.


## Final license and distribution verification — 2026-12-15

- Scoped Apache-2.0 for original AGI-X work: **MERGED** — [PR #25](https://github.com/m92523253-svg/AGI-x/pull/25), commit `2d430dd0badf03ef96891286b13b9807bb34c577`.
- Main package metadata: **LICENSE file declared**.
- Source distribution: **built and verified** — 18,484,089 bytes, 755 entries; contains `LICENSE`, `LICENSE-SCOPE.md`, `NOTICE`, `THIRD_PARTY_NOTICES.md`; package metadata references `LICENSE`; `src/agix/` present.
- Archive install CI: **PASS** — 263 passed, 1 warning; compileall and `agix-peer --help` passed; generated archive under 25 MB.
- Documentation quality: **PASS**.
- External candidate patches: 2 context-verified, now include Apache license scope; both **prepared-not-submitted**.
- External PRs submitted: **0**. No third-party repository modified. Fork creation remains unavailable in the connected GitHub tools; korchasa's submission contract remains unclear.


## Public quickstart correction — 2026-12-15

[PR #27](https://github.com/m92523253-svg/AGI-x/pull/27) merged the README quickstart link to the self-contained Apache-2.0 source distribution. Final link-verification CI [run 49548713438](https://github.com/m92523253-svg/AGI-x/actions/runs/49548713438) passed the archive install, 263-test, compile, CLI, and archive-generation checks. The generated source ZIP is 18,484,092 bytes with SHA-256 `f32c991c4d6627c677f5adb99bda5136a0cdacfd1fec336f38ca9302b3606377`; GitHub Actions artifact expires 2027-03-15. External PRs remain 0.
