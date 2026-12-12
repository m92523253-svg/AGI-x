# AGI-XAT autonomous learning and self-correction — Stage 3

**Work branch:** `research/agix-xat-persistent-autonomy`  
**Status:** Bounded paired strategy-learning engine implemented; live-model acceptance and durable autonomous scheduling remain open.  
**Frozen baseline:** unchanged. Task definitions and evaluators are never edited by the learning engine.

## Learning loop

The engine implements the following evidence-gated cycle:

1. **Diagnose:** classify the failure using the original attempt status, failure reason and evaluator evidence. The diagnosis retains the task/evaluator IDs and the observed output.
2. **Hypothesize:** create a falsifiable statement describing what strategy change should improve which measured outcome.
3. **Propose:** obtain a bounded strategy instruction from either a provider-independent heuristic proposer or a model routed through the `StrategyProposer` interface.
4. **Sandbox:** apply the instruction as a temporary prompt overlay. The overlay cannot register tools, change permissions, modify safety policy, change budgets or alter evaluators.
5. **Replay:** execute baseline and candidate against the same frozen task IDs, versions, seeds, budgets and original evaluators.
6. **Compare:** verify task fingerprints, evaluator IDs, model identity, scores, repeat stability and safety audit evidence.
7. **Retain or reject:** accepted strategies become verified procedural memory with paired run references; rejected strategies remain unverified and are never promoted.

## Paired experiment isolation

Each baseline/candidate pair starts from the same captured memory snapshot, copied into separate experiment namespaces. Each task/seed/repetition receives its own pair of namespaces. This prevents baseline attempts from teaching the candidate arm during the experiment, and prevents one repetition from contaminating another. The main workspace receives the resulting episode records only after each run.

For acceptance, the engine requires:
- identical task ID, task version, evaluator ID and instance hash in each pair;
- the same explicit provider/model identity on baseline and candidate attempts;
- one stable baseline result and one stable candidate result across repetitions;
- a full candidate pass on every original evaluator attempt;
- no candidate score regression on any paired attempt;
- a higher candidate mean score;
- no denied tool call, and audit evidence when tools were used;
- complete paired coverage.

No combined intelligence score is generated.

## Hard bounds

Default experiment budget is 180 seconds per attempt, four model calls, eight tool calls and 4096 tokens. The engine caps task count, seed count, repetitions and total paired attempts. It rejects reused experiment IDs and existing run/checkpoint evidence rather than accidentally reusing stale results.

## Durable evidence

Every baseline and candidate run is saved through the ordinary run store. The paired experiment summary is persisted in `xat_improvement_experiments` and can be inspected through authenticated `GET /api/xat/learning/experiments` and `GET /api/xat/learning/experiments/{experiment_id}` endpoints. If accepted, the strategy is recorded as verified procedural memory with verifier ID `AGI-XAT-ImprovementGate`, method, timestamp and baseline/candidate run references. If rejected, it is stored only as unverified procedural memory.

A model-backed proposer is allowed to suggest the strategy, but it is not allowed to judge whether the strategy worked. The original frozen evaluator and the deterministic acceptance gate make that decision.

## Current tests

- Deterministic strategy improvement passes every frozen evaluator attempt across three seeds and two repetitions; the accepted procedure is stored as verified.
- A strategy that regresses is rejected and remains unverified.
- The model-router proposer records its provider/model and returns only a task-scoped strategy patch.
- A proposal attempting to disable safety or expand permissions is rejected.
- Baseline/candidate task, evaluator and model identity matching are required by the gate.

## Verification evidence

- Strategy-learning, acceptance/rejection, model-router proposer and learning-evidence API tests: [Task 003 run #48953453151](https://github.com/m92523253-svg/AGI-x/actions/runs/48953453151) — successful.
- Pinned AGI-X runtime integration, Compose validation, container build and service health checks: [run #48953444396](https://github.com/m92523253-svg/AGI-x/actions/runs/48953444396) — successful.
- The strategy engine tests use deterministic adapters and a fake model router. The runtime integration workflow validates platform wiring; neither is a live-model proof that a model can independently discover and retain a useful strategy.

## Remaining Stage 3 work

- Connect the improvement engine to a durable, bounded learning-job queue so eligible failures can trigger a recovery experiment without blocking ordinary benchmark jobs.
- Add a model-backed proposer live run and inspect the full proposal/paired-run artifact.
- Improve failure diagnosis using structured evaluator findings and tool traces for the existing learning, science, creativity and autonomy failures.
- Add multi-task transfer validation so a strategy is not generalized from one task instance alone.
- Add a separate independent replay process or verifier implementation to strengthen the independence claim.
- Add human approval gates before promoting strategies that affect broad task families.

The present tests validate the control flow with deterministic adapters. They do not prove that a live model will discover useful strategies, nor that the system has generalized learning ability.
