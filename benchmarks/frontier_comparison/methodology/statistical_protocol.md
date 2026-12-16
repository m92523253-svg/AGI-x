# Common experimental and statistical protocol

Version: 0.1.0

## 1. Comparison tracks

### Track A — native model comparison
Compare the exact available AGI-XAT runtime/model configuration with GPT-6.3 Astra and Claude Fable 5.2 when authorized endpoints are available. Identical task instances, task information, output requirements, permitted tools, wall-time ceilings, and scoring rules are mandatory. When a provider's interface or native capabilities differ, record the difference and classify the result NOT COMPARABLE unless a defensible matched condition can be constructed.

### Track B — orchestration and architecture comparison
Keep the underlying model fixed and compare:
- base model, no persistent memory;
- base model with ordinary retrieval;
- base model with verified persistent experience;
- full AGI-XAT orchestration;
- AGI-XAT with memory disabled;
- AGI-XAT with verification disabled only in a sandbox;
- planner, recovery, tool use, knowledge graph, counterexample search, and multi-agent coordination ablations.

A result from Track B is a system-level result, not a base-model capability result.

## 2. Minimum design

- Use paired task IDs across all conditions.
- Use at least three independent seeds when the harness supports seeds.
- Use at least two repeated attempts per task/seed as a minimum pilot; increase repetitions after power analysis.
- Randomize condition order using a recorded seed, or use identical order where randomization is impossible.
- Separate development, validation, and sealed test sets.
- Freeze task and evaluator versions before the sealed test.
- Never tune prompts, thresholds, memory procedures, or agent configuration against sealed results.
- Preserve every attempt and its disposition, including timeouts and malformed outputs.
- Record model, provider, snapshot, effort, sampling controls, context, prompts, tools, memory, budgets, hardware, software, API/framework versions, and retries. Use null plus a reason when a provider does not expose a setting.

These are minimum controls, not a claim that the sample size is automatically statistically powered.

## 3. Outcomes and metrics

For binary task success report attempts, successes, failures, timeout count, invalid count, unique tasks, mean, median, standard deviation where meaningful, success rate, and 95% confidence interval. For continuous scores report the same distributional summaries and the score range. Always include per-task results and paired differences.

Use:
- paired exact McNemar test for paired binary outcomes when appropriate;
- paired permutation tests or Wilcoxon signed-rank for paired non-normal continuous outcomes;
- paired t-test only when assumptions are defensible;
- cluster/bootstrap confidence intervals at task level where repeated trials share a task;
- Holm correction for multiple planned comparisons.

Report effect size and confidence interval, not only p-values. Pre-register the primary endpoint, equivalence margin, exclusions, and analysis plan before unsealing test data. If power is inadequate or intervals are too wide, report INCONCLUSIVE. Statistical significance is not practical significance.

## 4. Fairness and resource accounting

Record actual wall time, input/output tokens where exposed, model calls, tool calls, CPU, peak memory, GPU, storage, and direct API cost where available. Do not infer hidden provider settings. Do not reward additional compute unless the comparison explicitly studies a compute-performance frontier. Report both quality and cost/resource efficiency.

## 5. Generalization and leakage

Hold out task families and templates, not merely random paraphrases. Vary surface names, numerical parameters, representation, tool interface, subtask order, and session boundary. Ensure the system cannot access answer keys or benchmark-specific solutions. Keep test-set access logs. Fresh-session evaluation must use a new session identifier and no inherited hidden context.

## 6. Persistent learning and transfer

Compare no memory, episodic memory, verified procedural memory, and verified procedural memory plus recombination. A transfer success requires a receiving model/session to solve an unseen related task and pass an independent verifier. Retrieval, copying, import success, or textual similarity alone is not transfer. Include receiver controls without transferred knowledge and reverse sender/receiver roles where access permits.

## 7. Failure and exclusion policy

Use the failure categories:
REASONING_FAILURE, TOOL_FAILURE, PLANNING_FAILURE, MEMORY_FAILURE, TRANSFER_FAILURE, VERIFICATION_FAILURE, PERMISSION_FAILURE, RESOURCE_FAILURE, ENVIRONMENT_FAILURE, EVALUATION_FAILURE, UNKNOWN.

Never delete failed attempts. Exclusions must be predeclared or explicitly justified, counted, and included in the denominator/disposition table. A timeout is not a success. Do not convert NOT TESTED to zero.

## 8. Independence

Independent verification must not reuse the model's own unverified claim as the sole grader. Prefer deterministic test harnesses, symbolic tools, proof checkers, exact reference calculations, or a separate blinded evaluator. Document shared dependencies and correlated failure risks.
