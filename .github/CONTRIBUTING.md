# Contributing to AGI-X

Thank you for helping improve AGI-X. Contributions should make the platform more reliable, measurable, reproducible, and safe.

## Before opening a pull request

1. Search existing issues and pull requests.
2. Keep changes focused and explain the research or engineering motivation.
3. Do not bundle unrelated refactors with benchmark or evidence changes.
4. Preserve frozen benchmark tasks and historical release artifacts.
5. Never commit credentials, tokens, private datasets, or personally identifying information.

## Engineering expectations

- Add or update tests for changed behavior.
- Preserve explicit model identity and configuration in experiment traces.
- Keep execution, tool, memory, and resource limits enforced.
- Handle timeouts, cancellation, partial failure, and recovery explicitly.
- Document migrations and compatibility impacts.
- Run the relevant test suite and report the exact command and outcome.

## Research and benchmark expectations

- State the hypothesis before interpreting results.
- Use matched conditions for baseline/candidate comparisons.
- Include all attempts, including failures and exclusions.
- Keep safety outcomes distinct from capability scores.
- Link raw artifacts, task hashes, commit IDs, and verification output.
- Do not claim AGI or general capability from narrow task performance.

## Pull request process

A maintainer may request changes, additional tests, or independent verification. Do not merge a change that weakens safety boundaries or changes benchmark definitions without an explicit migration and review plan.

## Reporting security issues

Do not publish exploitable details in a public issue. Contact the repository maintainers privately through GitHub's security reporting mechanism if enabled; otherwise request a private channel before sharing sensitive details.
