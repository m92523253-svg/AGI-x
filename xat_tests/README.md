# AGI-XAT legacy/runtime integration tests

This directory contains the original Task 003 integration tests for the AGI-XAT runner, API, runtime adapter, job lifecycle, and adversarial behavior.

## Coverage

- Core runner and task/evaluator integration.
- Adapter/runtime invocation and structured attempt records.
- API authorization and loopback-only unauthenticated mode.
- Persistent job submission, retry, worker lease/fencing, completion/failure semantics, and recovery.
- Adversarial input handling and evidence integrity.

## Running

```bash
python -m unittest xat_tests.test_agix_xat -v
python -m pytest -q xat_tests/
```

Some integration/adversarial tests require the pinned AGI-X Stage 8.14.4.7 runtime archive to be present and installed. The Task 003 GitHub Actions workflow verifies the archive CRC and extraction paths before installation. Do not replace that prerequisite with a mock while reporting a live-runtime test as passed.
