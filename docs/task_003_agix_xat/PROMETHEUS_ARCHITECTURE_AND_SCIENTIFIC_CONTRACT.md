# PROJECT PROMETHEUS — architecture and scientific contract

**Status:** Experimental architecture under implementation  
**Branch:** `research/prometheus-csg`  
**Research date:** 2026-12-16

## 1. The narrowed research thesis

PROMETHEUS will test whether a frozen reasoning model, paired with bounded active experimentation and a persistent library of typed executable mechanisms, can solve structurally new tasks more reliably or cheaply than equally resourced text-memory and flat executable-cache baselines.

The project does **not** assume that the complete proposed architecture is beneficial. Evolution, autonomous metacognition, cross-model teaching, and broad open-ended discovery are hypotheses to earn through ablations, not prerequisites.

The first decisive target is deliberately small:

1. Receive a hidden-rule environment through a bounded public interface.
2. Maintain competing candidate mechanisms.
3. Select an experiment that separates their predictions.
4. record predictions before observing the result.
5. Reject candidates contradicted by the result.
6. Compile a surviving mechanism into a restricted typed program.
7. Test it on sealed held-out cases.
8. Preserve its program, boundaries, provenance and evidence in an append-only genome registry.
9. Reopen the registry and independently reproduce the mechanism's result.

## 2. Terminology: keep different objects separate

A genome must not collapse every kind of useful knowledge into one object.

| Object | Meaning | What it does not establish |
|---|---|---|
| Mechanism model | Hypothesis about how environment outcomes are generated | That the hypothesis is uniquely identified |
| Experimental policy | Procedure for choosing informative tests | That the chosen tests are causally sufficient |
| Action skill | Procedure intended to achieve an outcome | That its internal explanation is true |
| Synthesis operator | Procedure that proposes or repairs candidate programs | That a proposal is valid |
| Evidence certificate | Tests, assumptions, provenance and uncertainty supporting a bounded claim | A universal proof or AGI certification |

The Causal Skill Genome is a container for these typed artifacts and their evidence. Its name is a research label, not a guarantee that every stored program is a causally identified mechanism.

## 3. Epistemic boundaries

PROMETHEUS must distinguish:

- **Observational prediction:** predicting outputs under the observed data-generating regime.
- **Interventional prediction:** predicting outcomes under explicitly executed interventions.
- **Counterfactual identification:** identifying an individual unit's outcome under an alternative treatment. This requires additional assumptions and is not implied by observational or interventional prediction accuracy.
- **Program correctness:** executing a typed program according to its specified semantics.
- **Empirical support:** passing a finite, declared set of tests.
- **Formal verification:** proving a property relative to a formal specification and its assumptions.

The current hidden-rule worlds test deterministic prediction and, in the causal family, a narrow linear interventional response function. They do not establish general causal discovery or individual counterfactual identification.

The falsifier reports counterexamples found in sealed tests. If a mechanism survives those tests, the correct statement is "survived the sampled held-out tests", not "proved correct".

## 4. Current module map

| Module | Responsibility | Current status |
|---|---|---|
| `worlds.py` | Five deterministic hidden-rule families, agent-facing sessions and isolated evaluators | Implemented; CI pending |
| `experimentalist.py` | Prediction-first experiment selection by candidate disagreement per unit cost | Implemented; CI pending |
| `mechanisms.py` | Typed integer AST, static validation and bounded pure interpreter with semantic port contracts | Implemented; CI pending |
| `falsifier.py` | Sealed held-out execution, counterexample extraction and evidence digest | Implemented; CI pending |
| `genomes.py` | Append-only SQLite CSG versions, provenance, lifecycle and evidence-gated promotion | Implemented; CI pending |
| `composition.py` | Dependency-ordered composition with semantic port/context checks | Implemented; CI pending |
| `identifiability.py` | Exact finite binary SCM equivalence and counterfactual-identifiability evaluator | Implemented; CI pending |
| `swarm.py` | Persistent bounded role-based task scheduler, recovery, independent review and acceptance ledger | Implemented; worker adapters and live coding-agent integration pending |
| `transfer.py` | Fresh-session cross-model transfer and controls | Not started in PROMETHEUS; existing AGI-XAT harness remains separate |
| `evolution.py` | Candidate mutation, specialisation, selection and retirement | Deferred pending cache comparison |
| `metacognition.py` | Capability graph and bounded research planning | Deferred pending evidence |
| `evaluation.py` | Frozen multi-arm benchmark and ablations | Initial design required |

## 5. Environment contract

The orchestrator owns a `WorldBundle` containing two distinct capabilities:

- `WorldSession`: agent-facing bounded operations and observations.
- `WorldEvaluator`: evaluator-only answer key and sealed holdout cases.

Only the serialized public state and the session action interface may be exposed to the reasoning model. Never pass the bundle or evaluator object to a model-accessible tool.

The current separation is an API boundary inside one Python process, not a hardened security boundary. A production evaluation must move the evaluator and answer key to a separate process or service with no model-accessible introspection path.

World identifiers are derived from a seed digest; raw seeds are not returned in the agent-visible public state. Evaluator seeds, hidden parameters, holdout cases and expected outputs remain private.

### World families

1. **Arithmetic:** hidden integer affine transformation.
2. **Sequence:** hidden quadratic sequence generator.
3. **Causal:** confounded observational relationship plus explicit interventions in a bounded linear structural model.
4. **Tool:** hidden modular affine tool behaviour.
5. **Adversarial:** deterministic rule change after a hidden interaction threshold.

The current typed DSL can evaluate arithmetic, sequence, causal and tool programs. The adversarial family currently supports declarative hypothesis evaluation; a piecewise conditional DSL extension is not yet implemented.

## 6. Experimentalist contract

The experimentalist receives candidate hypotheses and a set of candidate actions with explicit positive costs.

It:

- Predicts each candidate's output before the experiment.
- Groups hypotheses by predicted output.
- Computes predictive entropy.
- Selects the highest information-gain-per-cost action.
- Records the prediction before the observation.
- Updates the candidate set after the observation.
- Reports misspecification if no candidate predicted the actual outcome.

It does not claim a calibrated Bayesian posterior. Current probabilities are empirical proportions across the finite candidate set. The next research step is to compare this simple disagreement selector against random and classical active-design baselines, then evaluate calibration separately.

## 7. Mechanism DSL and execution

The initial DSL supports:

- Integer constants.
- Declared integer inputs.
- Addition.
- Subtraction.
- Multiplication.
- Modulo with zero-divisor rejection.
- Input bounds.
- Output bounds.
- AST node and depth limits.

It has no Python evaluation, imports, filesystem, network, reflection, dynamic dispatch or arbitrary host-code execution.

A valid program is not automatically trusted. It must be evaluated by a separate evaluator, and its code hash must remain bound to the genome evidence.

## 8. Genome lifecycle and provenance

Current statuses:

- `candidate`
- `verified`
- `transferred`
- `trusted` (reserved; no automatic promotion operation)
- `quarantined`
- `retired`

Every state transition appends a new version. Prior versions are never updated in place. Each record is SHA-256 checksummed and linked to the previous version checksum.

The checksum detects accidental or uncoordinated record modification; it is not a digital signature and does not defend against an attacker who can rewrite the database and all checksums. Stronger authenticity requires authenticated write permissions, external append-only storage or signed evidence.

Promotion to `verified` requires an independent verifier receipt, complete held-out success, falsification cases and a digest of the evidence. Transfer requires a distinct donor and receiver model, fresh-session evidence and positive gain against controls. The `trusted` state is reserved for a separate human governance process and is not reachable through the autonomous registry API.

## 9. Red-team findings incorporated

The independent red-team review changes the initial roadmap in these ways:

1. No claim of counterfactual identification from finite intervention tests.
2. No privileged evaluator counterexamples may be fed back into the learner.
3. Final audit generators and labels remain sealed from all adaptive components.
4. A flat executable cache is a mandatory baseline before genome evolution.
5. Cost must include discovery, model calls, interventions, verification, retrieval and maintenance.
6. Start with one proposer and one deterministic evaluator; treat multi-agent concurrency as an ablation.
7. Start append-only; defer autonomous mutation of trusted knowledge.
8. Keep the evaluator in a separate process for security evaluation.
9. Add DSL-mismatch, hidden-confounding, drift, poisoning and non-identifiability tracks separately.
10. Remove a complex component if it cannot beat a simpler alternative at matched cost.

## 10. Mandatory comparison arms

The first evaluation must compare at least:

1. Random experiment selection + bounded synthesis.
2. Disagreement-directed experiment selection + the same synthesis.
3. Frozen model + same DSL and compute budget, no persistent memory.
4. Frozen model + flat executable cache.
5. Structured CSG records without evolution.

When testing the representation itself, give flat-cache and CSG arms the same candidate programs, acquisition data, retrieval budget and context budget. Otherwise, an apparent genome advantage may simply be more information or more search.

Report fixed-intervention-budget and matched-total-cost results. Include worst-family performance, failures, timeouts, negative transfer and confidence intervals clustered by mechanism family.

## 11. Persistent swarm execution

The swarm scheduler stores individual assignments in SQLite and records task-state transitions in an append-only event table. It supports bounded concurrency, dependency gates, retry budgets and restart recovery.

A worker may report implementation or test evidence, but cannot mark its own work verified, integrated or accepted. Independent review and acceptance are separate ledger operations with distinct reviewer/approver identities and evidence references.

The default swarm contains 15 role-specific assignments. This is an orchestration capability, not proof that 15 live coding agents have been connected. The connected environment supplied four independent research-agent workstreams; no external coding-agent workspace or Vercel team was available. The lead orchestrator is implementing repository changes directly. Model-backed worker adapters remain a separate integration task.

## 12. Research acceptance gates

A capability claim is accepted only when:

- The task generator and evaluator are frozen before scored runs.
- The agent cannot access hidden parameters or answer keys.
- Predictions are recorded before observations.
- Raw attempts and configuration hashes are retained.
- A distinct evaluator reproduces the score.
- The candidate is tested on structural holdouts, not merely new random seeds.
- The baseline has equal or explicitly reported resources.
- Ablations establish which subsystem contributes the gain.
- Costs and negative transfer are reported.
- The claim is limited to the measured estimand and conditions.

If structured genomes cannot beat a flat executable cache and bounded synthesis on sealed structural holdouts at matched total cost, do not build a more elaborate genome-evolution system to rescue the thesis.
