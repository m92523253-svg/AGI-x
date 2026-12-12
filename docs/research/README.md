# Research

This section is the index for AGI-X research plans and experiment records.

## Research record requirements

Every published investigation should identify:

- Research question and falsifiable hypothesis.
- Scope, exclusions, and safety boundaries.
- Exact repository commit and environment.
- Model/provider identity and relevant configuration.
- Frozen task set, sampling method, seeds, and attempt count.
- Baseline and candidate procedures.
- Scoring rubric, verifier, and statistical treatment.
- Raw artifact locations and cryptographic checksums where practical.
- Failed, missing, excluded, and invalid attempts.
- Limitations, reproducibility instructions, and conclusion strength.

## Active research areas

- **AGI-XAT 2.0** — autonomous learning, persistent experience, capability remediation, and controlled evaluation. Treat current work as experimental until its artifacts and independent checks support stronger conclusions.
- **Autonomous research workflows** — planning, tool use, execution, verification, and evidence capture.
- **Persistent experience learning** — storing both successful and unsuccessful attempts, retrieving relevant history, and measuring whether it changes future performance.

## Publishing a new experiment

Create a versioned directory under this section, for example `experiment-001/`. Include a protocol, configuration, result summary, artifact manifest, and limitations. Never overwrite a completed experiment's raw results; publish a new run identifier instead.
