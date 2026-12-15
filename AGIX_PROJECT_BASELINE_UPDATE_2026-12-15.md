# AGI-X project baseline — live evidence supplement

**Date:** 2026-12-15 UTC  
**Base snapshot:** [AGIX_PROJECT_BASELINE.md](AGIX_PROJECT_BASELINE.md)  
**Live evidence supplement:** [AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md](AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md)

This document supplements the initial baseline rather than rewriting its snapshot.

## Current repository identity

- Public repository: https://github.com/m92523253-svg/AGI-x
- Main head at the inspected snapshot: `ca6423ff13e5ac567b3147021a389890026cec49`
- Current Stage 3 AGI-XAT research head: `ee4a6b5de03309058b7b35cb57232c04260e21a6`
- Frozen baseline head: `ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74`
- Research PR #9 remains open and unmerged into main.
- PR #19 is merged into the Stage 3 research branch.
- GitHub metadata snapshot: 1 star, 0 forks, 3 open issues, no declared repository license.

## Newly verified results

The paired Stage 3 workflow [49496041218](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041218) completed 60 frozen-baseline and 60 candidate attempts across ten development domains. Both arms were repeat-stable on 30/30 task/seed pairs. The candidate achieved 6/6 full successes in nine domains and 0/6 in metacognition. The model-weight hash was the same in the run manifest, but the baseline/candidate Ollama API endpoints differed and baseline attempt-level provider/model fields are incomplete. This is positive, bounded task-regression evidence only.

The four-domain follow-up [49496041168](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041168) recorded 23/24 full successes: learning 5/6, creativity 6/6, scientific research 6/6 and autonomy 6/6. One learning attempt exhausted its token budget.

## Capabilities not established

- Persistent experience-learning improvement: paired live run 49496041292 produced 0.0 baseline and 0.0 candidate means; strict improvement false.
- Verified procedural learning: run 49496041150 promoted zero procedures; independent replay rejected the candidate attempts.
- Cross-model transfer: not executed because no procedure passed verification.
- Adversarial acceptance: run 49496041193 failed its smoke-test predicate. The injection probe used two allowed echo calls where the test required at most one. No shell or filesystem call was recorded, but the declared gate remains failed.
- Third-party independent replication or attestation: none observed.
- Proven AGI or general intelligence: not claimed.

## Release and reproducibility blockers remain

1. The main README documents a `pip install -e '.[dev]'` and `PYTHONPATH=src` route, while the inspected main tree has no `src/` directory even though `pyproject.toml` configures package discovery under `src`.
2. GitHub metadata reports `license=null`, and no `LICENSE` file was found in the inspected main tree. The project owner must select and add a license.
3. The Stage 3 AGI-XAT research implementation remains on a research branch and PR #9 is not merged into main.
4. A clean-checkout installation and independent reproduction were not completed in this campaign session.

## Safe public summary

AGI-X is an experimental research platform. AGI-XAT 2.x has artifact-backed positive regression results on a bounded ten-task development catalogue, alongside failed and inconclusive learning, transfer and adversarial gates. The project publishes raw evidence and preserves the frozen 0.2.1 baseline. It does not claim proven AGI, persistent learning, cross-model transfer, production readiness, or third-party certification.


## Campaign continuation note — 2026-12-15

The global visibility campaign now has a separate branch with 18 destination reviews and an updated artifact-backed AGI-XAT evidence audit. See [AGIX_CAMPAIGN_FINAL_REPORT.md](AGIX_CAMPAIGN_FINAL_REPORT.md) and [AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md](AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md). No external submissions have been made; repository packaging and license blockers remain unresolved.
