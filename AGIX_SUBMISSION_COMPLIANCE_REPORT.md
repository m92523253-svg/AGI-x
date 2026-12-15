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
