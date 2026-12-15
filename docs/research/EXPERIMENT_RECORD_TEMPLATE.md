# Experiment record template

> Status: template. Copy this file into a new, uniquely named experiment directory. Do not edit a completed run in place. AGI-X is an experimental research platform; results from a bounded task do not establish general intelligence.

## 1. Identity

- Experiment ID:
- Title:
- Owner:
- Created (UTC):
- Repository:
- Exact commit SHA:
- Protocol version:
- Status: proposed / running / completed / failed / superseded

## 2. Research question and hypothesis

### Question

State one question that can be answered by the proposed procedure.

### Hypothesis

State the expected observation and the conditions under which it should occur.

### Disconfirmation rule

State in advance what result would reject the hypothesis or make the result inconclusive.

### Scope

Describe what this experiment can and cannot establish.

## 3. Protocol (freeze before running)

- Task set and version:
- Task-set SHA-256:
- Evaluator name, version, and SHA-256:
- Baseline condition:
- Candidate condition:
- Model/provider and exact model identifier:
- Prompt/template version and hash:
- Configuration file and hash:
- Random seeds:
- Planned repetitions:
- Sampling procedure:
- Inclusion/exclusion rules:
- Stopping rule:
- Primary metric:
- Secondary metrics:
- Statistical summary and decision threshold:

Record protocol changes as a new protocol version. Do not silently change the evaluator, task set, or decision rule after inspecting results.

## 4. Environment and resources

- OS and version:
- Runtime and version:
- Dependency lockfile or environment specification:
- Hardware / accelerator:
- Relevant environment variables (names only; never values containing secrets):
- Network requirements:
- Runtime limit:
- Memory / compute limits:
- Model/API calls:
- Estimated and actual cost, if available:

## 5. Execution record

Record every planned attempt, including failures, timeouts, invalid outputs, and excluded attempts.

| Attempt ID | Condition | Seed | Status | Duration | Output reference | Failure / exclusion reason |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | | |

Do not report only successful attempts. Explain every exclusion and retain the original record.

## 6. Results

- Number planned:
- Number started:
- Number completed:
- Number failed:
- Number excluded:
- Primary metric and calculation:
- Baseline result:
- Candidate result:
- Per-task or per-domain results:
- Variability / uncertainty:
- Missing data:

Include the evaluation command and its exact output or a durable reference to it.

## 7. Verification and reproduction

Provide commands that work from a clean checkout, exact required files, and any optional credentials or compute. Clearly separate offline steps from live-provider steps.

- Clean environment setup:
- Data/artifact retrieval:
- Evaluation command:
- Expected output:
- Independent verification procedure:
- SHA-256 manifest:

A result is not independently replicated merely because the original maintainer reran it.

## 8. Deviations, failures, and threats to validity

Record:

- Protocol deviations.
- Evaluator or task defects.
- Data leakage or contamination risks.
- Familiarity or repeated-task effects.
- Model/provider changes.
- Infrastructure failures.
- Failed and invalid attempts.
- Potential selection or reporting bias.
- Other plausible explanations.

## 9. Interpretation

State only what the observed data supports. Distinguish implementation correctness, task-specific empirical performance, transfer, learning, and broader capability claims. Do not infer general intelligence from a narrow benchmark or a passing test.

## 10. Artifact manifest

| Path / URL | Description | SHA-256 | Retention / access |
| --- | --- | --- | --- |
| | | | |

Never commit credentials, private data, or provider secrets. If artifacts cannot be redistributed, document the access restriction and provide a reproducible alternative where possible.

## 11. Review and correction history

- Reviewer:
- Review date:
- Challenges raised:
- Corrections:
- Superseding experiment/report:
