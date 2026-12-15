# External GitHub target research

**Evidence cut:** 2026-12-15 UTC  
**Method:** Live GitHub repository metadata, README and contribution-policy inspection where accessible. Scores are an internal prioritization aid, not endorsement or predicted acceptance.

## Ranked candidates

Score weights: technical relevance 25, audience relevance 20, contribution acceptance 20, activity 15, evidence requirements 10, discovery value 10.

| Rank | Repository | Score | Observed activity / fit | Recommendation |
|---:|---|---:|---|---|
| 1 | https://github.com/korchasa/awesome-ai-agents | 84 | 49 stars, 43 forks, pushed 2026-12-14; categorized directory, README says project PRs welcome | DEFERRED; no CONTRIBUTING.md or structured source data found; resolve project readiness and confirm maintainer expectations |
| 2 | https://github.com/onishimura/awesome-ai-agent-evals | 80 | 3 stars, 6 forks, pushed 2026-12-14; agent-evaluation-focused list; CC0 | DEFERRED; no defensible section fit for current cross-domain catalogue; seek maintainer clarification and resolve license/reproduction blockers |
| 3 | https://github.com/jbogocz/awesome-automated-ai | 76 | 6 stars, 7 forks, pushed 2026-12-15; weekly-refreshed automated AI/ML catalog with ML/research agents category | INVESTIGATE; contribution and automated eligibility rules still need direct review |
| 4 | https://github.com/genai-io/awesome-agent-evals | 71 | 3 stars, 13 forks, last pushed 2026-06-29; evaluation resources list; CC0 | DEFERRED until AGI-XAT has a reproducible benchmark release and current maintainer activity is reconfirmed |
| 5 | https://github.com/aloth/awesome-ai-agents | 63 | 124 stars, 157 forks, pushed 2026-12-15; broad directory, CC0 | DEFERRED: explicit rule requires 100+ stars or an established organization for open-source projects; AGI-X currently has 1 star and no established-org qualification |
| 6 | https://github.com/benchflow-ai/awesome-evals | 58 | 1,072 stars, 187 forks, pushed 2026-12-09; curated evaluation resources | DEFERRED: contribution policy requires evidence of use outside the author's organization; project currently has no independently established external adoption evidence |
| 7 | https://github.com/TeleAI-UAGI/Awesome-Agent-Memory | 52 | 757 stars, 218 forks, pushed 2026-12-15; highly active agent-memory catalog; Apache-2.0 | REJECT for current AGI-X description: policy excludes general agent frameworks where memory is a minor feature |
| 8 | https://github.com/Amz34/awesome-agent-infrastructure | 45 | 1 star, 2 forks, pushed 2026-12-15; automated production infrastructure list | REJECT: its stated automated gate requires at least 800 stars; AGI-X is far below the threshold |
| 9 | https://github.com/HaoyuanXu/awesome-multi-tool-agents | 42 | 5 stars, 1 fork, pushed 2026-12-06; literature/catalog for multi-tool-agent papers and benchmarks | DEFERRED: intended for papers, benchmarks and official implementations; AGI-X has no citable paper and is not a benchmark result to claim |
| 10 | https://github.com/mnemoverse/awesome-agent-memory | 41 | 70 stars, 117 forks, pushed 2026-12-14; agent-memory systems and benchmarks; CC0 | REJECT for current project positioning: policy excludes general agent frameworks where memory is a minor feature |
| 11 | https://github.com/Umar-444/Awesome-Artificial-Intelligence-Agents | 48 | 0 stars, 0 forks, last pushed 2025-01-03; broad list | REJECT for now: inactive for nearly two years and no dedicated CONTRIBUTING.md was found |
| 12 | https://github.com/musichen/awesome-artificial-intelligence | 36 | 17 stars, 6 forks, pushed 2026-10-29; strict quality-gated AI resource list; MIT | DEFERRED/REJECT: hard evidence and distinctiveness bar; current AGI-X has no external-use evidence and the main clean-install path is unverified |

## Policy details verified

### onishimura/awesome-ai-agent-evals

Contribution guide: https://github.com/onishimura/awesome-ai-agent-evals/blob/main/CONTRIBUTING.md

- Entries must be agent-focused, maintained or citable, and linked to a primary source.
- No paid/affiliate promotion; vendor-self-reported leaderboards are not accepted.
- One sentence or two short sentences, no marketing language.
- One entry per PR preferred; PR description should explain why it qualifies and give last activity date.
- Link checker runs on every PR.
- AGI-XAT may be a candidate benchmark entry only if the task catalog, evaluator, raw artifacts, replay instructions and limitations are directly inspectable. Do not present it as an independently validated leaderboard.

### genai-io/awesome-agent-evals

Contribution guide: https://github.com/genai-io/awesome-agent-evals/blob/main/CONTRIBUTING.md

- Accepts tools, libraries, benchmarks and methodology specifically for evaluating agents.
- Explicitly excludes agent frameworks, generic benchmarks without agent relevance, closed/private tools, preprints without code/reproducible artifacts, and marketing pages.
- Requires a one-line, link-first, factual entry.
- AGI-X platform alone is out of scope; AGI-XAT may fit only as a benchmark resource once its reproducible artifact package is stable.

### aloth/awesome-ai-agents

Contribution guide: https://github.com/aloth/awesome-ai-agents/blob/main/CONTRIBUTING.md

- Open-source projects need commits within six months and 100+ stars or an established organization.
- No promotional content or paid placements.
- Suggestion issue first is available; PR requires fork and one-line README entry.
- AGI-X currently does not meet the explicit 100-star condition and has no established-organization evidence. Do not submit now.

### TeleAI-UAGI/Awesome-Agent-Memory

Contribution guide: https://github.com/TeleAI-UAGI/Awesome-Agent-Memory/blob/main/CONTRIBUTING.md

- Primary-purpose memory products, memory papers, benchmarks and substantial educational resources only.
- General agent frameworks where memory is a minor feature are explicitly out of scope.
- Open-source products under 100 stars go into an Emerging projects section; factual description up to 25 words.
- AGI-X is not a dedicated memory system, so no submission is appropriate.

### mnemoverse/awesome-agent-memory

Contribution guide: https://github.com/mnemoverse/awesome-agent-memory/blob/main/CONTRIBUTING.md

- Same primary-purpose memory scope; general agent frameworks where memory is a minor feature are out of scope.
- One entry per PR, alphabetical, one factual sentence, no marketing copy.
- AGI-X is not an appropriate entry in its current form.

### benchflow-ai/awesome-evals

Previously inspected repository guidance states that a new project needs evidence of external use (for example external issues/PRs, stars, or third-party write-up); projects without users outside the author's organization are deferred. Self-submission requires affiliation disclosure. AGI-X does not currently meet the external-use evidence bar.

### musichen/awesome-artificial-intelligence

Previously inspected curation policy uses a high quality threshold (80/100), practical value, evidence and distinctiveness; product homepages/marketing assets and unsupported adoption claims are rejected. AGI-X's current packaging and licensing blockers make a submission premature.

## Next discovery round

Before a submission:
1. Recheck each target's current README and contribution guide on the day of submission.
2. Inspect the actual destination section and duplicates.
3. Confirm whether it accepts project repositories, benchmark suites, papers or only tools.
4. Check exact formatting and automated tests.
5. Disclose the author's affiliation.
6. Submit only one focused PR per target, after independent review.

No external repository has been modified and no PR has been submitted in this campaign.


## Additional destinations inspected — 2026-12-15

Two further relevant lists were inspected after the initial 12-target round. The current total is 18 destinations investigated.

| Repository | Live metadata | Policy finding | Disposition |
|---|---|---|---|
| https://github.com/kaushikb11/awesome-llm-agents | 1,637 stars, 422 forks, pushed 2026-12-13, CC0-1.0 | Research & Experimental section is in scope, and self-submissions are allowed. However, new entries require at least 25 stars or publication by a recognized organization/research lab. AGI-X currently has 1 star and no verified recognized-lab qualification. | DEFERRED — hard eligibility threshold not met. Do not attempt to bypass it. |
| https://github.com/backblaze-labs/awesome-agent-infrastructure | 20 stars, 79 forks, pushed 2026-12-01, CC0-1.0 | Requires an established tool (≥3 months public) plus an adoption signal of ≥100 stars, ≥1,000 monthly package downloads, or independent use/coverage. It also excludes research-only agents without usable code. AGI-X currently has no clean install on main and no independent adoption evidence. | REJECTED FOR CURRENT STATE — fails adoption/usable-tool bar. Reconsider only after those facts materially change. |

The first-round top candidates remain korchasa/awesome-ai-agents (general project directory) and onishimura/awesome-ai-agent-evals (AGI-XAT benchmark-only). Neither is a blanket approval: destination-specific format, licensing, and reproducibility requirements still apply. The exact policy excerpts and current state are documented in the compliance report.


## Final section-fit correction — 2026-12-15

A deeper read of the onishimura README shows its benchmark list is organized into specialized sections (coding, web/browser, tool use, computer use/OS, and multi-agent/long-horizon). AGI-XAT's current one-task-per-domain development catalogue does not cleanly fit the multi-agent/long-horizon section. Do not shoehorn it into that category. Keep onishimura as DEFERRED until maintainers clarify an appropriate cross-domain section and the project has a usable, licensed reproduction package.

korchasa remains a conditional discovery candidate, not a submission-ready destination: README says PRs are welcome, but no CONTRIBUTING.md or structured entry data was found in the repository root. Reconfirm exact entry format and maintainer expectations before drafting a PR. Main-branch package and license blockers still apply.


## Additional lower-priority destinations inspected — 2026-12-15

Four more repositories were inspected, bringing the total research inventory to 18. They are not immediate submission targets.

| Repository | Live metadata | Contribution policy / fit | Disposition |
|---|---|---|---|
| https://github.com/Git-Deoloper/Awesome-AI-Agents | 1 star, 15 forks, 8 open issues, pushed 2026-11-26, Apache-2.0 | Has a detailed CONTRIBUTING guide, a Markdown table format, and welcomes agent-related entries. It requires an official working link, maintenance evidence, accurate description and correct category; no hard star threshold was found. | DEFERRED — AGI-X main currently has no explicit license and the documented install path is unverified; low discovery value. |
| https://github.com/alexbevi/awesome-agent-frameworks | 7 stars, 13 forks, pushed 2026-07-03, NOASSERTION license | Curated list with structured `data/frameworks.json`; requires neutral factual description, star badge, correct category, sorted entry, regenerated README and validation scripts. | DEFERRED — main package/install and license blockers prevent a strong framework listing today; repository activity is less recent than top candidates. |
| https://github.com/kyrolabs/awesome-agents | 3,049 stars, 1,120 forks, pushed 2026-12-09, no declared license | Contribution guide requires open-source projects with demonstrated traction, quality and maintenance; brand-new or low-traction projects are commonly auto-closed. | REJECTED FOR CURRENT STATE — AGI-X has no declared license and no demonstrated traction; star count of the destination does not waive its inclusion criteria. |
| https://github.com/uhub/awesome-agent | 9 stars, 12 forks, pushed 2026-12-15, no declared license | Large broad directory; no CONTRIBUTING.md was found and no clear entry-validation process was established. | DEFERRED — unclear contribution contract, no license evidence and low discovery value. |

These additions increase the candidate count, not the number of qualified submissions. The top two conditional candidates remain deferred as recorded above.


## Destination-specific patch preparation — 2026-12-15

Two exact README patch candidates were prepared against the currently inspected destination files and committed in the campaign branch:

1. **Git-Deoloper/Awesome-AI-Agents** — candidate row for the `Agent Evaluation & Observability` section, using the maintainer's exact three-column Markdown table format. The wording describes AGI-X as experimental and explicitly says the reported results are task-specific and do not establish AGI. Its CONTRIBUTING guide requires a fork, a branch and a PR. The available GitHub connection has no fork-creation operation, so no PR was submitted. Project package readiness is also unresolved.
2. **korchasa/awesome-ai-agents** — candidate row for `LLM-Powered Platforms`, positioned alphabetically in the current README list. The repository README says project PRs are welcome, but the repository root contains only README.md and LICENSE; no CONTRIBUTING.md or structured source-data file was found. The exact submission workflow is therefore not confirmed. No PR was submitted.

Patch files:
- `campaign/patches/Git-Deoloper-Awesome-AI-Agents.patch`
- `campaign/patches/korchasa-awesome-ai-agents.patch`

These are prepared patches, not submissions or maintainer-approved entries. The two destinations are not marked compliance-approved. The patches must not be represented as accepted or published. The repository remains public but unlicensed, and the documented main-branch install path remains broken/unverified.


## Post-fix target readiness — 2026-12-15

The former project-level licensing and install-path blockers have been resolved: scoped Apache-2.0 is merged on `main`, and the README quickstart points to a CI-verified self-contained source distribution (263 tests passed, 1 warning; compile and CLI passed). This removes those two project-readiness objections but does not change the destination-specific acceptance rules.

- **Git-Deoloper/Awesome-AI-Agents:** its contribution instructions require a fork and pull request. The one-line patch has been refreshed with the scoped Apache-2.0 status and its insertion context rechecked. It remains prepared-not-submitted because the connected GitHub tool set does not expose fork creation; do not push directly to the target repository.
- **korchasa/awesome-ai-agents:** the patch is refreshed and context-verified, but the README's invitation to submit PRs does not define enough detail about source format or review requirements. Defer pending maintainer clarification and a fork.
- **onishimura/awesome-ai-agent-evals:** licensing is resolved, but the current benchmark does not defensibly fit the list's multi-agent/long-horizon category. Remain deferred.
- **Threshold-gated lists:** star and independent-adoption requirements remain unmet. Do not submit through alternate routes to evade those rules.

No external PR or community post has been submitted. External PRs submitted: 0.
