# Maintainer verification checklist

This is a lightweight checklist for a small, experimental research-software project. It is not a promise of response times, production support, or security certification.

## Pull request review

Before merging a change, check:

- [ ] The change has one bounded purpose and its scope is clear.
- [ ] The implementation follows the actual supported source layout.
- [ ] Tests exercise externally observable behavior, not only internal constants.
- [ ] Relevant error, timeout, cancellation, and recovery paths are considered.
- [ ] Offline tests do not require private credentials or paid services.
- [ ] Live-provider tests are clearly optional and are not required for ordinary pull requests.
- [ ] Dependency and workflow changes are explained.
- [ ] Workflow permissions remain least-privilege.
- [ ] Untrusted pull-request code cannot access secrets or elevated tokens.
- [ ] Benchmark task definitions and evaluators remain frozen, or changes have an explicit migration plan.
- [ ] Research claims link to raw attempts, configuration, model identity, and evaluator version.
- [ ] Failures and exclusions are reported.
- [ ] No credentials, private keys, personal data, or sensitive prompts are committed.
- [ ] Documentation and compatibility notes are updated.

## CI design principles

Required pull-request checks should be deterministic, bounded, and runnable without external credentials:

1. Formatting and lint checks.
2. Focused unit tests.
3. Controlled offline integration tests.
4. Package build and installation smoke test, once the canonical package layout is verified.

Keep live model calls, remote backend experiments, hardware-specific tests, and expensive evaluations in manually initiated or otherwise explicitly controlled workflows. Do not expose repository secrets to fork pull requests. Use read-only permissions by default, pin third-party actions to reviewed immutable references, set timeouts, and avoid logging secrets or private experiment content.

Do not add a required check until its command has been run successfully against the canonical source tree.

## Release checklist

- [ ] Release is explicitly classified as experimental or stable based on evidence; do not imply production readiness without validation.
- [ ] Tag identifies the exact source commit.
- [ ] Package metadata, tag, and release notes agree on version.
- [ ] Clean installation succeeds in the documented environment.
- [ ] Required offline tests pass.
- [ ] Build artifact contents are inspected.
- [ ] Supported runtime and dependency versions are stated.
- [ ] Breaking changes and migration steps are documented.
- [ ] Known limitations and unsupported deployment modes are visible.
- [ ] Research artifacts and reproduction instructions are preserved.
- [ ] SHA-256 checksums are published where useful.
- [ ] No secrets or private data are included.

## Research correction procedure

When a result is challenged:

1. Preserve the original report and raw evidence.
2. Identify the exact claim, commit, task set, evaluator, model, and run.
3. Recompute the disputed result from the retained raw attempts.
4. Classify the issue (data, evaluator, execution, analysis, or interpretation).
5. Record the correction and its effect on conclusions.
6. Publish a new version or correction note linked to the original; do not silently overwrite history.

## Solo-maintainer routine

**Weekly:** inspect new issues, failing required checks, high-impact defects, and open contribution blockers. Pick one bounded next task.

**Monthly:** run a clean installation and offline smoke test; review dependencies, workflow permissions, experiment artifact availability, and supported runtime combinations.

**Before release:** complete the release checklist and inspect the final artifact.

Avoid response-time promises or support commitments that cannot be sustained.
