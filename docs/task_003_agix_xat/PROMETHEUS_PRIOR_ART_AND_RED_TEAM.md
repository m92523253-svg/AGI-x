# PROMETHEUS prior-art review and independent red-team findings

**Review date:** 2026-12-16  
**Status:** Research synthesis; implementation recommendations, not experimental proof

## 1. Executive finding

The broad architecture has substantial prior art. Continual experimentation, persistent skills, executable program libraries, evolutionary search archives, causal interventions and cross-task composition are not individually novel.

The defensible question is narrower:

> Under equal model, data, context and compute budgets, do typed, executable, intervention-tested mechanism records improve structural generalisation, recombination, retention and cost over an ordinary episodic store or flat executable cache?

No reviewed paper establishes that the complete PROMETHEUS combination works. No novelty or AGI claim is made.

## 2. Closest prior art and implementation implications

| Work | Established overlap | Important limitation / PROMETHEUS response |
|---|---|---|
| [HExA — Hierarchical Experimentalist Agents](https://arxiv.org/html/2606.29315) and [official code](https://github.com/General-Exp-3-Continual-Learning-Agent/HeXA-Hierarchical-Experimentalist-Agents) | Continual experimentation, actor/evolver loop, skill and mistake records, retrieval and transfer | Strong overlap with experimentalist-plus-memory. Compare text skills against typed executable records under equal budgets. |
| [Latent Assembly](https://arxiv.org/abs/2611.39310) | Causal discovery and cross-task linking of executable operations | Direct overlap with causally qualified composable operations. PROMETHEUS should begin with an external typed runtime, not neural activation extraction. Include text-composition controls. |
| [CORAL](https://arxiv.org/abs/2604.01658) and [official code](https://github.com/Human-Agent-Society/CORAL) | Multi-agent evolution, persistent attempts/notes/skills, asynchronous research and executable artifacts | Multi-agent evolutionary research is established. Start with one proposer and one deterministic evaluator; make swarm concurrency an ablation. |
| [Heuresis research-search strategies](https://arxiv.org/abs/2606.25198) and [code](https://github.com/a-antoniades/Heuresis) | Search archives, parent selection, diversity and strategy evolution | Novelty graders and agent-written claims can be unreliable. Score valid artifacts and sealed performance, not novelty prose. |
| [Heuresis / agentic causal discovery benchmark](https://arxiv.org/abs/2610.22846) | Agentic causal graph discovery with baseline algorithm comparisons | Names and graph structure can leak answers. Anonymize variables and compare against classical methods and algorithm routers. |
| [CL-Bench](https://arxiv.org/abs/2606.05661) and [code](https://github.com/pgasawa/continual-learning-bench) | Stateful versus stateless continual-learning evaluation | Full-context ICL can be strong. Use paired stateful/stateless controls and variant switches; do not treat memory retrieval as learning. |
| [CL-bench: Context Learning](https://github.com/Tencent-Hunyuan/CL-bench) | Learning unfamiliar facts, rules, procedures and empirical laws from context | Context learning is not online continual learning or causal mechanism discovery. Use only as a secondary interpretation test. |
| [CLE](https://arxiv.org/html/2610.33956) | Long-horizon task ladders with persistent artifacts and feedback/revision | Feedback and extra attempts can be confounded. Match attempts and compare retained-state against reset conditions. |
| [Voyager](https://arxiv.org/html/2305.16291) and [code](https://github.com/MineDojo/Voyager) | Persistent executable skills, retrieval, automatic curriculum and feedback-driven repair | Executable skill libraries predate PROMETHEUS. Add causal assumptions, boundary tests and independent evidence; compare against a flat code cache. |
| [DreamCoder](https://dl.acm.org/doi/10.1145/3453483.3454080) and [code](https://github.com/ellisk42/ec) | Typed program synthesis, abstraction discovery, library learning and search guidance | Program abstraction is established; it does not establish causal correctness. Consider grammar-guided synthesis and minimum-description-length measures. |
| [FunSearch](https://www.nature.com/articles/s41586-023-06924-6) and [code](https://github.com/google-deepmind/funsearch) | LLM program proposals, executable evaluators and island-based search | Search can exploit evaluators. Keep private validation seeds and charge all proposal/evaluation cost. |
| [ReplaySCM](https://arxiv.org/abs/2605.08197) | Restricted Boolean DSL, held-out replay, legality checks and alternative-model witnesses | Replay success is not unique mechanism identification. Preserve multiple compatible mechanisms and report identifiability limits. |
| [Active Causal Discovery Benchmark](https://arxiv.org/abs/2609.31675) | Budgeted observation/intervention interface and classical active-design baselines | Classical PC plus greedy active orientation can outperform tested raw-active LLM conditions in its setup. Benchmark acquisition independently from inference. |
| [Alchemy](https://arxiv.org/abs/2102.02926) and [code](https://github.com/google-deepmind/dm_alchemy) | Hidden-state experimentation and ideal-observer comparisons | Useful later external validation; not a replacement for a minimal controlled prototype. |

## 3. Exact causal non-identifiability fixtures added to the prototype

The independent causal reviewer supplied two exact finite SCM pairs. They are now represented in `agix_xat/prometheus/identifiability.py` and covered by `tests/test_xat_prometheus_identifiability.py`.

### Pair A — indistinguishable under every permitted intervention, different individual counterfactual

Let independent binary variables (X,U) be fair coins.

- Model A: (Y=U).
- Model B: (Y=U\oplus X).

Both models have the same observational joint distribution and the same marginal distribution of (Y) under either hard intervention on (X). For the factual event (X=0,Y=0), however, the counterfactual under (do(X=1)) is 0 in Model A and 1 in Model B.

The evaluator must therefore report that this individual counterfactual is **not identified within the compatible model class**, even though observational and interventional prediction are indistinguishable. The implementation uses exact rational enumeration, not Monte Carlo approximation.

### Pair B — same observational data, different intervention response

The latent-confounding model uses (U\sim Bernoulli(1/2)), (E\sim Bernoulli(1/5)), (X=U\oplus E), (Y=U). The direct-cause model uses (V\sim Bernoulli(1/2)), (N\sim Bernoulli(1/5)), (X=V), (Y=X\oplus N).

Both have the same observational cells: 0.4 on each diagonal cell and 0.1 on each off-diagonal cell. But the intervention response differs: the confounded model has (P(Y=1\mid do(X=x))=0.5) for both values, while the direct-cause model has 0.2 for (x=0) and 0.8 for (x=1).

This fixture checks that the learner does not infer causal direction from observational fit alone.

These are small exact counterexamples, not a comprehensive causal benchmark. They test the core epistemic distinction and provide a foundation for richer latent-variable, non-faithful, partial-observability and non-identifiability suites.

## 5. Five critical conceptual distinctions

### 3.1 Prediction is not identification

A model can predict observed or interventional outcomes without uniquely recovering the data-generating mechanism. Distinct causal models can be observationally and interventionally equivalent while disagreeing about individual counterfactuals.

PROMETHEUS must record the estimand, assumptions, allowed interventions and identification status. When several mechanisms remain compatible, preserve the version set or abstain.

### 3.2 Falsification must not leak the answer key

A hidden evaluator may use its private ground truth to score a submitted program. Its answer key, counterexamples and final holdout labels must not be fed back into the learner during the scored evaluation. Public-interface observations and evaluator-only reports are separate evidence channels.

### 3.3 A genome can be a useful program without being a causal explanation

A reusable program that predicts outcomes is not automatically a true causal model. A skill that achieves an objective is not automatically an explanation of why it works. Store mechanism models, action skills, experimental policies, synthesis operators and evidence certificates as distinct typed objects.

### 3.4 Persistent state can become training leakage

A benchmark is not held out if an adaptive component can write test feedback into memory, prompts, retrieval indices, evolutionary archives or strategy state. Split by generator lineage and mechanism family, freeze the complete system before final audit, and retain a no-update shadow system.

### 3.5 Different model names are not proof of transfer

Cross-model transfer must use fresh sessions, distinct immutable model identities, equal task instances, no-genome controls, sham/irrelevant-genome controls and independent evaluation. Executing a supplied program is not the same as learning to derive or adapt it.

## 5. Ranked red-team risks

| Priority | Risk | Required control |
|---|---|---|
| Critical | Non-identifiable counterfactuals are reported as facts | Preserve equivalence classes, identify estimands, calibrate abstention |
| Critical | Falsifier becomes privileged oracle | Separate public experiments, formal counterexamples and private evaluator |
| Critical | Persistent memory contaminates holdouts | Sealed audit streams, immutable snapshots, no-write evaluation |
| Critical | Poisoned genomes spread through retrieval and recombination | Untrusted-data treatment, append-only provenance, quarantine and descendant invalidation |
| High | DSL encodes the benchmark answer space | Variable renaming, grammar-shift tests, out-of-language tasks |
| High | Apparent learning is extra context or compute | Equal-context, equal-attempt and equal-total-cost cache baselines |
| High | Typed composition breaks semantic assumptions | Effects, units, context and dependency hashes; revalidate every composition |
| High | Model-selected experiments are less efficient than classical baselines | Compare random, disagreement, information-gain and classical selectors |
| High | A valid AST still causes resource exhaustion | Small total interpreter, strict budgets, no host-code execution |
| High | Correlated agents validate each other's blind spots | Independent executable evaluator; model critiques are advisory |
| High | Search and verification overhead erase gains | Cost ledger and quality-cost frontier |
| Medium-high | Synthetic worlds omit confounding, drift or partial observability | Separate assumptions and realism tracks; do not average incompatible regimes |

## 6. Recommended minimal decisive prototype

Build only:

1. Small deterministic hidden-rule worlds with explicit public action interfaces.
2. One frozen proposal model (or deterministic hypothesis fixture for initial tests).
3. A small typed AST and pure interpreter.
4. A candidate mechanism set.
5. A prediction-disagreement experiment selector.
6. A versioned append-only skill/genome store.
7. An evaluator isolated from the learner.
8. A held-out counterexample report.
9. A flat executable-cache baseline.

Do not begin with unrestricted code evolution, a large agent swarm, model-weight updates, neural activation extraction or complex metacognition.

## 7. First three decisive experiments

### Experiment 1 — Identification and oracle-leak audit

Include identifiable worlds, intervention-separable worlds and observational/interventional equivalence classes. Compare random, disagreement-directed and model-selected experiments. Keep privileged evaluator counterexamples in a separate diagnostic upper-bound arm.

Measure interventional prediction, ambiguity-set coverage, unjustified confident claims and experiment cost. A system that guesses one arbitrary generator when multiple mechanisms remain compatible fails the epistemic gate.

### Experiment 2 — Genome versus flat cache

Compare no memory, equal-context raw episodes, flat executable cache, structured CSG records and an oracle-retrieval diagnostic. Use sealed suffixes with new parameters, variable renaming, unseen compositions, changed boundaries and new primitive families.

Match acquisition history, candidate programs, context and compute when testing the representation. Measure first-attempt success, forward/negative transfer, retention and total acquisition-plus-deployment cost.

Remove structured genomes if they cannot beat the flat cache at matched cost on structural holdouts.

### Experiment 3 — Persistence under poisoning and drift

Compare the best simple system with one added component at a time: recombination, evolution or metacognition. Include clean, corrupted, attacker-poisoned and mechanism-drift streams. Keep final attack scenarios private and include a no-update shadow system.

Measure clean utility, attack success, unauthorized writes, descendant contamination, recovery delay, calibration and cost. Any sandbox escape or evaluator-state access is an immediate stop condition.

## 8. Implementation decisions adopted for this branch

- Use a pure typed interpreter; no arbitrary generated Python.
- Treat the hidden evaluator as a separate capability and document that in-process object separation is not a hardened sandbox.
- Remove raw seeds from agent-visible world state and world identifiers.
- Keep the current causal world explicitly narrow: linear structural equations and interventional prediction, not general counterfactual identification.
- Call the falsifier's outputs sampled counterexamples; survival is not proof.
- Require recorded verifier evidence for genome promotion.
- Use append-only version transitions and preserve quarantined/retired records.
- Defer genome evolution and metacognition until the CSG arm beats a flat cache.
- Make the independent evaluator and benchmark agent able to reject every capability claim.

## 9. Sources

- HExA: https://arxiv.org/html/2606.29315
- Latent Assembly: https://arxiv.org/abs/2611.39310
- CORAL: https://arxiv.org/abs/2604.01658
- Heuresis research search: https://arxiv.org/abs/2606.25198
- Agentic causal discovery benchmark: https://arxiv.org/abs/2610.22846
- CL-Bench: https://arxiv.org/abs/2606.05661
- CLE: https://arxiv.org/html/2610.33956
- Voyager: https://arxiv.org/html/2305.16291
- DreamCoder: https://dl.acm.org/doi/10.1145/3453483.3454080
- FunSearch: https://www.nature.com/articles/s41586-023-06924-6
- ReplaySCM: https://arxiv.org/abs/2605.08197
- Active Causal Discovery Benchmark: https://arxiv.org/abs/2609.31675
- Alchemy: https://arxiv.org/abs/2102.02926
- AgentDojo: https://arxiv.org/abs/2406.13352
- MemMorph: https://arxiv.org/html/2605.26154

This review is a map of related work and failure modes. It does not certify the implementation or establish novelty.
