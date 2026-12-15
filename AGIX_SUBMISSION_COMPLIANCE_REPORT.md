# External submission compliance report

**Evidence cut:** 2026-12-15 UTC

## Decisions

| Target | Decision | Reason / required condition |
|---|---|---|
| korchasa/awesome-ai-agents | DEFERRED | README welcomes PRs, but no CONTRIBUTING.md or structured source data was found; confirm exact format and maintainer expectations, then resolve AGI-X package/license blockers |
| onishimura/awesome-ai-agent-evals | DEFERRED | The list has no clearly fitting general/cross-domain benchmark subsection; the available Multi-agent & long-horizon section is not a defensible fit for AGI-XAT's current bounded one-task-per-domain catalogue. Reconsider only after maintainer/category clarification and a clear license/reproduction package |
| jbogocz/awesome-automated-ai | DEFERRED | Relevant automated-AI/research-agent catalog; CONTRIBUTING and automated eligibility gate not yet verified |
| genai-io/awesome-agent-evals | DEFERRED | Benchmark-only fit; stale-ish last activity and require code/reproducible artifact; refresh maintainer activity and package before submission |
| aloth/awesome-ai-agents | DEFERRED | Open-source entries require 100+ stars or established organization; current project has 1 star |
| benchflow-ai/awesome-evals | DEFERRED | Requires external-use evidence; no qualifying independent adoption evidence found |
| TeleAI-UAGI/Awesome-Agent-Memory | REJECTED | General agent frameworks where memory is a minor feature are explicitly out of scope |
| Amz34/awesome-agent-infrastructure | REJECTED | Automated inclusion gate requires at least 800 stars |
| HaoyuanXu/awesome-multi-tool-agents | DEFERRED | Literature/research catalog; no citable AGI-X paper or benchmark publication yet |
| mnemoverse/awesome-agent-memory | REJECTED | General agent frameworks where memory is a minor feature are explicitly out of scope |
| Umar-444/Awesome-Artificial-Intelligence-Agents | REJECTED | Last meaningful update observed 2025-01-03; no CONTRIBUTING.md found |
| musichen/awesome-artificial-intelligence | DEFERRED | High evidence/distinctiveness bar; current install/license gaps and no external-use evidence |

## Global blockers

1. The main branch has no declared license. This prevents an accurate open-source licensing claim.
2. Main branch README install instructions do not match the inspected source tree.
3. AGI-XAT 2.0 is on a research branch and PR #9 remains unmerged.
4. Persistent verified learning and cross-model transfer have not passed frozen acceptance.
5. No independent external adoption evidence was found.
6. External fork creation is not available through the connected GitHub tool set inspected in this session. Do not bypass a target's contribution process by pushing to its repository.

## Publication rule

No PR is submitted until the target is reconfirmed, a destination-specific patch is prepared, affiliation is disclosed, a maintainer policy check is recorded, and a second review verifies every claim. No PR has been submitted as of this report.


## Additional policy checks — 2026-12-15

| Target | Decision | Reason |
|---|---|---|
| kaushikb11/awesome-llm-agents | DEFERRED | Self-submissions are allowed, but new entries require ≥25 stars or publication by a recognized organization/research lab. AGI-X has 1 star and no verified recognized-lab qualification. |
| backblaze-labs/awesome-agent-infrastructure | REJECTED FOR CURRENT STATE | Requires ≥100 stars, ≥1,000 monthly package downloads, or independent use/coverage, and excludes research-only agents without usable code. AGI-X has no qualifying adoption signal and the main install path is unverified. |

The general directory and benchmark-only candidates remain conditional. A policy threshold is not a negotiation target; do not use an alternate submission route to evade it.


## Submission disposition correction — 2026-12-15

The initial conditional approval for onishimura/awesome-ai-agent-evals is superseded by a stricter section-fit review. Its current README groups agent benchmarks under specialized categories; the closest section is **Multi-agent & long-horizon**, while the current AGI-XAT catalogue is a bounded cross-domain task set and does not establish long-horizon or multi-agent evaluation. Do not force-fit the entry or request a new category for self-promotion. Mark it DEFERRED pending maintainer clarification and a usable, licensed reproduction package.

The korchasa/awesome-ai-agents directory remains an exploratory candidate only: its README welcomes PRs, but no CONTRIBUTING.md or structured source data was found in the repository root; the actual README entry format and acceptance process need confirmation. It is not approved for submission while the AGI-X package/license blockers remain.


## Additional lower-priority decisions — 2026-12-15

| Target | Decision | Reason |
|---|---|---|
| Git-Deoloper/Awesome-AI-Agents | DEFERRED | Welcomes PRs and has a clear table format, but AGI-X currently lacks a declared license and a verified clean install; low discovery value. |
| alexbevi/awesome-agent-frameworks | DEFERRED | Structured JSON/generated README process is clear, but the project is curated, less recently updated, and AGI-X lacks a usable main-branch package/license. |
| kyrolabs/awesome-agents | REJECTED FOR CURRENT STATE | Requires open-source status, demonstrated traction, quality and maintenance; AGI-X has no declared license and no demonstrated external traction. |
| uhub/awesome-agent | DEFERRED | No CONTRIBUTING.md or clear submission contract found; no declared repository license and low discovery value. |


## Superseding readiness update — 2026-12-15

The two former project-readiness blockers have now been addressed:

1. **License:** scoped Apache-2.0 is present on `main`, merged through [PR #25](https://github.com/m92523253-svg/AGI-x/pull/25), commit `2d430dd0badf03ef96891286b13b9807bb34c577`. The grant covers enumerated original AGI-X-authored work and identifiable original AGI-X source within the Stage 8.14.4.7 cumulative source distribution. Third-party, separately licensed, nested archive, data, generated, and unknown-provenance materials are excluded. See `LICENSE-SCOPE.md` and `THIRD_PARTY_NOTICES.md`.
2. **Packaging:** the main README now directs users to the validated cumulative source archive. The permanent archive-install workflow passes on Python 3.11: 263 passed, 1 warning; compileall, installed CLI, license metadata, and licensed archive creation all passed. Documentation quality also passed.

This does **not** mean every external target is now eligible. Explicit star/adoption gates remain unmet; onishimura's benchmark category fit remains unproven; korchasa's contribution workflow remains unclear. Git-Deoloper's target guide requires a fork and PR. The connected GitHub tools expose no fork-creation action, so its context-verified patch remains prepared-not-submitted. No external repository was modified and no external PR was submitted.


## Final public distribution and submission gate — 2026-12-15

[PR #27](https://github.com/m92523253-svg/AGI-x/pull/27) is merged. The README quickstart now points to the self-contained Apache-2.0 licensed source artifact generated by CI, not the historical ZIP without embedded license documents. The latest verified build is [run 49548713438](https://github.com/m92523253-svg/AGI-x/actions/runs/49548713438); 263 tests passed with one warning, and compile, CLI, license metadata, archive size, and license-document checks passed. The artifact is retained until 2027-03-15.

The project's own license and package-install blockers are no longer reasons to defer a listing. However, external submissions remain limited by each target's independent rules: Git-Deoloper requires a fork and PR (fork creation is not available in the connected GitHub tools); korchasa has no explicit contribution guide or structured source format; onishimura remains a category-fit mismatch; and star/adoption thresholds at other targets remain unmet. Both destination-specific patches are context-verified and prepared, but **no external PR has been submitted**. Do not claim external acceptance or adoption.
