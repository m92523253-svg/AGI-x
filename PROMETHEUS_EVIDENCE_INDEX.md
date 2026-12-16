# PROMETHEUS Evidence Index

| Evidence | Reference | What it establishes | Limitation |
|---|---|---|---|
| Baseline transfer harness CI | [Run #49741537616](https://github.com/m92523253-svg/AGI-x/actions/runs/49741537616) | Existing commit compiled and its configured test job passed | Does not establish live model transfer |
| Corrected discovery implementation | [Commit 5fd7c3f](https://github.com/m92523253-svg/AGI-x/commit/5fd7c3fbf083f776173fd560abd9ce6c8d9cfd6a) | Seed-blind discovery code, tests, campaign runner and CI artifact step are present | Awaiting corrected CI and campaign artifact verification |
| Intermediate failure | [Run #49758037789](https://github.com/m92523253-svg/AGI-x/actions/runs/49758037789) | Compile failure was observed and diagnosed | Not a passing validation |
| Corrected validation | [Run #49758295008](https://github.com/m92523253-svg/AGI-x/actions/runs/49758295008) | Intended full validation of corrected revision | Outcome must be checked; artifact not yet verified |

## Required evidence for the first Unknown Universe campaign

The CI workflow is configured to upload:

- `prometheus-unknown-universe-v1.json`
- `prometheus-unknown-universe-v1.json.sha256`

The campaign is configured for seeds 431, 503 and 719. Each seed records the discovery trace, predictions, observations, selected mechanism, evaluator-only ground truth, holdout result, falsification result, CSG persistence recovery, fresh-session replay and no-genome rediscovery control.

Do not treat the campaign as demonstrated until the artifact is downloaded, its checksum is recomputed from the bytes, and the results are independently replayed.
