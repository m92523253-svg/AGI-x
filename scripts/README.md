# AGI-XAT scripts

This directory contains reproducible experiment runners, analysis/report utilities, replay verifiers, and controlled promotion tools.

## Main entry points

| Script | Purpose |
|---|---|
| `run_live_polynomial_generalization_v1_2.py` | Run the versioned polynomial induction/generalization task with declared seeds and repetitions |
| `verify_polynomial_generalization_artifact.py` | Independently reconstruct and replay polynomial task attempts |
| `run_live_experience_learning_pair.py` | Execute paired no-retrieval/retrieval experience-learning holdouts |
| `run_live_procedural_promotion.py` | Evaluate a candidate procedure under the promotion protocol |
| `promote_verified_experience.py` | Apply the explicit independent-verification promotion gate |
| `run_live_autonomous_research_cycle.py` | Execute a bounded model-proposed research design and preregistered experiment |
| `run_live_autonomous_paired_research.py` | Run a paired autonomous research comparison |
| `run_xat_transfer_holdouts.py` | Evaluate transfer on separate holdout instances |
| `xat_compare_runs.py` | Compare baseline/candidate runs under matched task/evaluator conditions |
| `xat_domain_regression_report.py` | Build domain-level regression scorecards |
| `xat_analyze_reproducibility.py` | Analyze repeatability and reproducibility evidence |
| `xat_cross_session_memory_experiment.py` | Exercise controlled cross-session storage/retrieval behavior |
| `xat_domain_scorecards.py` | Produce task/domain scorecards |
| `xat_live_adversarial.py` | Run bounded live adversarial probes |

## Execution rules

- Read each script's `--help` and the linked experiment protocol before execution.
- Pin and record model/provider identity and weight digest, task/evaluator versions, seeds, repetitions, resource budgets, and source commit.
- Use a disposable output directory; never overwrite baseline archives or historical artifacts.
- Preserve raw outputs, model logs, memory databases, replay results, and checksum sidecars.
- Treat live-model results as model-dependent experimental evidence; they are not interchangeable with deterministic unit tests.
- Promotion scripts must remain fail-closed. Do not bypass a rejected verification or improvement gate.

Examples of the primary local commands are maintained in the relevant workflow and experiment documents. They require the pinned dependencies and, for live runs, a configured local Ollama service/model.
