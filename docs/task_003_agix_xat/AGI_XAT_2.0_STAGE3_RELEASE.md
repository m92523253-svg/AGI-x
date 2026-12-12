# AGI-XAT 2.0 — Stage 3 Autonomous Learning and Persistent Intelligence

Status: engineering implementation on a research branch; acceptance pending CI and live-model regression.
This document does not claim AGI, general intelligence, or a passed benchmark.

## Stage 3.1 — Capability remediation

Changes in this milestone:
- Planner metadata accidentally nested in tool arguments is promoted back to the PlanNode schema before tool-argument filtering. Recognized metadata includes dependencies, risk, expected value, timeout, retry count, idempotency key, and success condition. Unknown tool arguments remain rejected and reported.
- Failed and timed-out attempts now retain provider, model, digest, and adapter identity when the configured adapter exposes them.
- Fractional remaining wall-time budgets are rounded up for the runtime's internal deadline; the outer XAT deadline remains authoritative.
- Scientific-design tasks use one typed `experiment_design` action. The model must supply a hypothesis, control group, independent/dependent variables, sample size, decision rule, and falsifier; the deterministic tool validates these seven fields and emits the evaluator-facing JSON. Echoing planning instructions is not accepted.
- Constrained creativity uses exactly three echo actions and explicitly checks all literal required concepts and the combined word limit.

The original frozen task catalog, task hashes, and evaluators are not changed by these runtime strategy fixes.

## Stage 3.2 — Persistent experience learning

Existing integrated services:
- XATRunner records successful, partial, failed, and invalid attempts as episodic experiences when a MemoryManager is configured.
- The 2.x memory contract supports episodic, semantic, procedural, strategy, and working records with provenance, confidence, expiry, and namespace isolation.
- SQLite and atomic JSON memory implementations support persistence beyond a single request; SQLite is the preferred concurrent backend.
- Memory lifecycle verification keeps newly learned procedures unverified until independent evidence supports promotion.
- Transfer and cross-session experiments are separate from the frozen baseline and must use unseen holdout instances.

Acceptance evidence must show restart survival, retrieval by a new session, and improvement on task instances excluded from strategy development. Replaying the same task is not evidence of transfer.

## Stage 3.3 — Autonomous strategy evolution

Existing bounded improvement services diagnose measured failures and propose strategy-only changes. ImprovementEngine evaluates baseline and candidate arms against identical frozen task IDs, seeds, evaluators, model identities, and repetitions. IndependentRawReplayVerifier reconstructs raw attempts and replays the frozen evaluator.

New capabilities: `generate_competing_strategies` obtains 2–5 distinct candidates from independent proposer calls; `run_strategy_tournament` evaluates them sequentially under identical task and seed conditions. It selects the best candidate only when both paired acceptance and independent raw replay pass. The winner alone is eligible for verified procedural-memory promotion. Failed or regressing candidates remain unpromoted.

No candidate may change evaluator code, tool allowlists, permissions, or safety controls.

## Stage 3.4 — Independent scientific research

The new `RouterResearchDesignProposer` creates falsifiable hypothesis and experiment proposals using only frozen task IDs and a caller-supplied registered-tool allowlist. `create_research_campaign_from_design` persists the proposed hypothesis and a bounded DRAFT campaign. Campaign activation remains an explicit operator action. Existing ResearchCampaign and hypothesis services support:
- explicit hypotheses and revisioned status transitions;
- milestone dependencies and bounded attempt, time, model-call, and tool-call budgets;
- experiment execution through the cognitive kernel;
- evidence references and independent outcome thresholds;
- supported, refuted, inconclusive, or blocked conclusions.

A generated research plan is not a completed investigation. Scientific conclusions require executed experiments, inspectable raw outputs, reproducible analysis, and evidence references. Unsupported claims must remain inconclusive or rejected.

## Stage 3.5 — Autonomous metacognition

Existing MetacognitiveMonitor assesses outcome distributions, domain scores, confidence calibration gaps, wall time, tool usage, failure categories, and model identity. It now also reports explicit capability limitations and a next research objective based on the weakest measured domain and confidence calibration. It recommends bounded next actions and flags when more evidence is required.

Metacognitive output is an assessment, not proof that the system understands itself. Confidence must be compared with observed evaluator outcomes over repeated trials.

## Release and safety gates

1. Preserve the Stage 2 / current 0.2.x baseline and all frozen task definitions.
2. Run the full deterministic test suite and the targeted remediation tests.
3. Rerun the exact same 24-attempt affected-domain regression with the original model identity, task hashes, seeds (11, 23, 37), and two repetitions.
4. Compare task-level scores and repeat stability against the prior raw artifact. Report each domain separately.
5. Run a separate multi-seed holdout-transfer experiment for persistent learning; do not mix holdout results into the frozen 24-attempt comparison.
6. Run at least two competing strategies on identical paired instances; publish all candidates, rejection reasons, replay evidence, and the deterministic winner-selection rule.
7. Publish research-campaign raw evidence and metacognitive calibration results.
8. Do not merge or deploy automatically. Keep the pull request reviewable and require owner approval.

## Known evidence boundary

The historical baseline 24-attempt artifact completed with integrity PASS but performance was incomplete: learning 6/6; creativity 0/6 full successes; scientific research 0/6; autonomy 0/6. Three attempts lacked attempt-level model identity, three attempts exceeded the wall-time budget, and planner metadata was reported as dropped. Those results remain unchanged.

The first remediation regression (run 12) also completed with integrity PASS: learning 6/6; creativity 6/6; autonomy 6/6; scientific research 0/6. Missing attempt-level model identities fell from 3 to 0, wall-time failures from 3 to 0, and all four task scorecards were repeat-stable. The remaining scientific-design failure triggered the typed experiment_design tool follow-up; its next frozen regression is pending.
