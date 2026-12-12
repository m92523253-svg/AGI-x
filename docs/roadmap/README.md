# Roadmap

The roadmap tracks proposed and active engineering milestones. A milestone is complete only when its acceptance criteria are met and evidence is linked.

## Development principles

- Preserve stable historical releases and benchmark baselines.
- Develop major changes on feature branches and review them through pull requests.
- Separate implementation completion from demonstrated capability.
- Prefer small, testable milestones with explicit rollback paths.
- Do not describe planned work as shipped.

## Current workstreams

### AGI-X platform

Continue improving modularity, reliability, observability, bounded execution, persistent storage, recovery, and independent verification. The precise status of each stage must be tied to its branch, commit, tests, and release artifact.

### AGI-XAT 2.0

Focus areas include capability remediation and persistent experience learning. Evaluation should preserve the existing benchmark baseline and compare matched attempts under the same model identity and conditions.

## Milestone status template

| Field | Required content |
| --- | --- |
| Milestone | Stable identifier and title |
| Status | Planned / Active / Blocked / Complete |
| Scope | What will and will not change |
| Acceptance criteria | Observable pass/fail conditions |
| Verification | Tests, benchmark, or independent review |
| Evidence | Commit, workflow run, artifact, checksums |
| Limitations | Remaining gaps and known risks |

Update this page when milestone status changes; keep detailed implementation plans and run evidence in their respective sections.
