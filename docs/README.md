# AGI-X Documentation

Welcome to the AGI-X documentation hub. This documentation describes an experimental research platform; it does not claim that AGI has been achieved.

## Start here

- [Project overview](../README.md) — purpose, status, capabilities, and quick start.
- [Architecture](architecture/README.md) — system boundaries, components, and data flow.
- [Research](research/README.md) — research questions, experiment records, and reproducibility.
- [Benchmarks](benchmarks/README.md) — evaluation methodology, scorecards, and evidence standards.
- [Roadmap](roadmap/README.md) — staged development and acceptance gates.
- [Contribution guide](../.github/CONTRIBUTING.md) — how to propose and validate changes.
- [Experiment record template](research/EXPERIMENT_RECORD_TEMPLATE.md) — a versioned protocol for hypotheses, frozen evaluators, complete attempts, resources, and reproduction.
- [Maintainer verification checklist](maintainer/VERIFICATION_CHECKLIST.md) — lightweight PR, CI, release, and research-correction checks.

## Documentation principles

1. Separate measured results from hypotheses and design intent.
2. Link claims to reproducible artifacts, test output, commit IDs, or primary data.
3. State model identity, configuration, task set, seeds, and evaluation conditions when relevant.
4. Record limitations and failed attempts; do not report only successful runs.
5. Treat diagrams as explanatory models, not proof that every depicted component is implemented.
6. Keep historical release artifacts immutable. Publish corrections as new, clearly versioned records.

## Where new material belongs

| Material | Location |
| --- | --- |
| System design, interfaces, trust boundaries | [architecture/](architecture/README.md) |
| Research plans, hypotheses, experiment protocols | [research/](research/README.md) |
| Benchmark methods, results, raw-evidence indexes | [benchmarks/](benchmarks/README.md) |
| Milestones, acceptance criteria, status | [roadmap/](roadmap/README.md) |

## Status vocabulary

- **Implemented** — present in the repository and covered by code or tests.
- **Experimentally demonstrated** — observed under stated, bounded conditions.
- **Planned** — proposed but not yet implemented or verified.
- **Unverified** — evidence is insufficient or unavailable.
- **Blocked** — a known dependency or limitation prevents completion.

Do not promote a capability from planned to implemented, or from implemented to demonstrated, without evidence.
