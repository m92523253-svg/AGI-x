# VEDI-001: Verified Experience-Driven Intelligence

**Status:** PROTOCOL DRAFT — NOT AN ACCEPTED EXPERIMENT  
**Project:** AGI-X / PROMETHEUS  
**Research branch:** `research/prometheus-math-first`  
**Protocol version:** 0.1.0

## 1. Research question

Does a system that extracts, verifies, stores, and retrieves a reusable mathematical mechanism from task A perform better on structurally different, held-out task B than an otherwise equivalent system without that mechanism?

VEDI-001 is an experiment about measurable transfer. It is not an AGI test and must not be reported as evidence of AGI.

## 2. Hypothesis and falsification

**Primary hypothesis H1:** Access to a verified mechanism learned from task A improves the receiving solver's success rate on held-out task B compared with both no-memory and sham-memory controls, without reducing independent verification rate.

**Null hypothesis H0:** Verified-mechanism access does not improve held-out task performance relative to controls.

H1 is not supported if any of the following occur:
- The verified-memory condition does not outperform the pre-registered primary control.
- The apparent benefit disappears when task families, not individual examples, are held out.
- The receiving solver is directly handed the answer or an executable that bypasses reasoning.
- The genome is invalid, its assumptions do not hold, or the verifier cannot independently check the output.
- Performance improves only on near-duplicates of task A.
- The gain is offset by a material increase in incorrect or unverified outputs.

## 3. Experimental unit and task construction

The experimental unit is one independently generated task-family instance, not one repeated solver attempt.

Construct task families with a shared abstract mechanism but different surface representations and parameters. The discovery family and transfer family must be distinct. Before running the confirmatory experiment:
1. Freeze task generators and their versions.
2. Freeze task-family split and random seeds.
3. Hash the task specifications and hidden evaluation set.
4. Keep evaluation instances unavailable to the mechanism extractor.
5. Publish the task-generation and scoring code, but keep confirmatory seeds and instances sealed until evaluation.

A simple affine mapping example may be used for a software smoke test, but it is too weak to constitute the entire scientific evaluation. The confirmatory suite must include multiple held-out mechanism families and at least one changed-representation transfer task.

## 4. Conditions

Use a paired, randomized, task-family-blocked design.

| Condition | Information available to receiver | Purpose |
|---|---|---|
| A. No memory | Task B only | Baseline |
| B. Verified genome | Task B plus a verified CSG for the relevant mechanism | Treatment |
| C. Sham genome | Task B plus a size/format-matched irrelevant genome | Retrieval and context control |
| D. Independent rediscovery | Task B plus discovery examples, but no stored genome | Rediscovery control |
| E. Fresh-session verified genome | New process/session, Task B plus serialized verified genome and proof receipt | Persistence and serialization check |

All conditions must use the same solver version, task distribution, resource budget, timeout, and verifier. Randomize condition order within each task-family block. Do not allow shared mutable state between conditions.

The receiving solver must interpret and adapt the mechanism representation. The harness must not simply call the genome's executable as a substitute for receiver reasoning. If executable mechanisms are intentionally evaluated, report that as a separate tool-use condition.

## 5. Genome contract

Each candidate genome must contain:
- Stable genome identifier and version.
- Mechanism type and typed input/output contract.
- Preconditions and explicit assumptions.
- Invariants and causal/structural dependencies where meaningful.
- Executable or formal representation.
- Independent verification method and verification receipt.
- Counterexamples and known failure cases.
- Applicability boundaries.
- Originating task and experiment provenance.
- Content digest and lifecycle state.

A genome may enter the treatment condition only if it is VERIFIED under a verifier independent of the discovery implementation. Passing the original examples is not sufficient. Verification must include exact checks or proofs where possible, held-out checks, boundary cases, and counterexample search.

## 6. Primary and secondary outcomes

**Primary outcome:** independently verified task success per task-family instance.

Secondary outcomes:
- Unverified answer rate.
- Incorrect answer rate.
- Completion rate.
- Attempts to completion.
- Wall-clock runtime.
- CPU time and peak memory where available.
- Verification time.
- Mechanism adaptation errors.
- Negative transfer rate.
- Retention after fresh process/session restart.

Always report numerator, denominator, missing/timeout count, and condition-specific resource budget. Do not combine attempted tasks and completed tasks in a way that hides failures.

## 7. Statistical plan

Use paired comparisons within task-family blocks. Report:
- Raw per-instance outcomes.
- Absolute difference in verified-success rate.
- Paired confidence interval.
- Exact or otherwise justified paired test.
- Effect size and uncertainty.
- Results by mechanism family, not only aggregate.

Determine sample size before confirmatory execution using a stated minimum effect of interest and a documented power or precision calculation. If the available sample is too small, label results exploratory and do not claim acceptance. Do not change sample size, exclusions, scoring, or primary outcome after inspecting treatment results without labeling the analysis exploratory.

## 8. Leakage and fairness controls

- Split by underlying mechanism family, not just by random example.
- Deduplicate normalized task representations across splits.
- Do not place evaluation answers in prompts, memory, logs accessible to the solver, or genome metadata.
- Freeze solver and verifier versions before evaluation.
- Keep the same inference/model configuration across conditions.
- Log all retrieved memory items and their digests.
- Use sham genomes matched for token/byte size and schema.
- Report all exclusions and failed runs.
- Run a clean-process evaluation and verify the persisted genome digest before use.

## 9. Reproducibility manifest

Each run must preserve:
`experiment_id`, `protocol_version`, `git_commit`, `dirty_tree`, `python_version`, `dependency_lock_hash`, `platform`, `solver_version`, `verifier_version`, `task_generator_version`, `dataset_hashes`, `condition`, `random_seed`, `resource_budget`, `start/end`, `raw_outcome`, `verification_receipt`, `artifact_hashes`, and `failure_classification`.

Store immutable raw results before calculating aggregate metrics. A failed run is retained and classified; it is not silently retried or removed. Retries must receive new run identifiers and link to the original failure.

## 10. Acceptance gate

VEDI-001 is accepted only when all are true:
1. The discovery mechanism is correct under documented assumptions.
2. Its proof/checking method is independent of the generator.
3. The transfer task family is held out by structure, not merely by parameter.
4. The receiving solver actually interprets/adapts the mechanism.
5. Verified-memory outperforms the pre-registered baseline and sham control by the pre-registered minimum effect.
6. The result is statistically and practically meaningful under the pre-registered analysis.
7. Verification rate does not regress and incorrect outputs do not materially increase.
8. Fresh-session replay reproduces the result.
9. Raw data, manifests, source commit, environment, and reproduction instructions are preserved.
10. At least one independent reproduction confirms the central finding.

Until every criterion is met, status remains **NOT DEMONSTRATED** or **EXPLORATORY**, as appropriate.

## 11. Implementation sequence

1. Map this protocol to existing task, genome, persistence, and verifier interfaces.
2. Add a deterministic experiment runner with condition isolation.
3. Add task-family split and leakage checks.
4. Add a receiver interface that consumes a genome representation without bypassing reasoning.
5. Add independent verifier adapters.
6. Add manifest and immutable result writer.
7. Add unit tests for randomization, isolation, digest validation, and failure preservation.
8. Run smoke tests only; label them software validation, not learning evidence.
9. Freeze confirmatory protocol and seeds.
10. Run bounded confirmatory experiments and independent reproduction.

## 12. Current limitations

This document defines a protocol, not a completed implementation. No VEDI-001 result is claimed here. Existing passing CI tests establish only the behaviors covered by those tests. They do not establish experience-driven learning, cross-domain transfer, or general intelligence.
